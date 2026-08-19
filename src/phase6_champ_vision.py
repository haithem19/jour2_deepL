"""Phase 6 : le champ de vision du modele.

Demontre, par le calcul (pas par l'entrainement), que la sortie du modele
de la phase 3 ne depend PAS de tout le témoignage - puis construit un
empilement dont le champ de vision (receptive field) depasse la longueur
maximale acceptee, le verifie experimentalement, et compare le score a la
phase 3.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from model import ShapeCNN, collate_batch
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import Vocab, tokenize
from train_shape import ShapeTextDataset, train_model, evaluate, make_collate
from torch.utils.data import DataLoader

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
MAX_LEN = 32
PHASE3_TEST_ACC = 0.5531
PHASE3_VAL_ACC = 0.5465


def receptive_field_table(kernel_size, dilations):
    rf = 1
    rows = []
    for i, d in enumerate(dilations, start=1):
        added = (kernel_size - 1) * d
        rf += added
        rows.append((i, d, added, rf))
    return rows


def print_rf_table(rows, max_len):
    print(f"{'couche':>6s} {'dilation':>9s} {'ajout au RF':>12s} {'RF cumulé':>10s}")
    for layer, d, added, rf in rows:
        print(f"{layer:6d} {d:9d} {added:12d} {rf:10d}")
    total_rf = rows[-1][3]
    print(f"\nRF total = {total_rf}  vs  longueur max acceptée = {max_len}  -> {'couvre' if total_rf > max_len else 'NE COUVRE PAS'} tout le témoignage")
    return total_rf


@torch.no_grad()
def perturbation_test(model, token_ids, vocab_size, probe_position):
    """Modifie le 1er jeton et regarde si LA FEATURE A LA POSITION LA PLUS
    ELOIGNEE bouge (pas la sortie poolee : le pooling agrege deja toutes
    les positions et rendrait le test insensible au receptive field, ce
    qui serait mesurer autre chose que ce qui est demande)."""
    model.eval()
    feats1 = model.forward_features(token_ids)         # (1, channels, seq_len)
    perturbed = token_ids.clone()
    perturbed[0, 0] = (perturbed[0, 0].item() + 1) % vocab_size
    if perturbed[0, 0].item() == 0:
        perturbed[0, 0] = 1
    feats2 = model.forward_features(perturbed)
    diff_at_probe = (feats1[0, :, probe_position] - feats2[0, :, probe_position]).abs().sum().item()
    return diff_at_probe


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}

    # longueur max acceptee (troncature de notre pipeline) et longueur mediane reelle
    all_lens = d["comments"].map(lambda t: len(tokenize(t)))
    print(f"Longueur max acceptée en entrée (troncature du pipeline): {MAX_LEN} jetons")
    print(f"Longueur médiane réelle des témoignages: {all_lens.median():.0f} jetons")
    print(f"(pour mémoire: 95e centile = {all_lens.quantile(0.95):.0f}, max observé = {all_lens.max()} jetons)\n")

    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=8000)

    # --- modele de la phase 3 : champ de vision insuffisant ---
    print("=== Montage de la phase 3 (3 couches, kernel=3, pas de dilatation) ===")
    shallow_rows = receptive_field_table(kernel_size=3, dilations=[1, 1, 1])
    shallow_rf = print_rf_table(shallow_rows, MAX_LEN)

    # --- nouvel empilement : dilatations 1,2,4,8,16 -> RF > MAX_LEN ---
    print("\n=== Nouvel empilement (5 couches dilatées, kernel=3) ===")
    deep_dilations = [1, 2, 4, 8, 16]
    deep_rows = receptive_field_table(kernel_size=3, dilations=deep_dilations)
    deep_rf = print_rf_table(deep_rows, MAX_LEN)

    # --- verification experimentale, sur un vrai relevé long ---
    long_row = d[d["comments"].map(lambda t: len(tokenize(t))) > 20].iloc[0]
    encoded = vocab.encode_text(long_row["comments"])[:MAX_LEN]
    token_ids = collate_batch([encoded], max_len=MAX_LEN)
    probe_position = len(encoded) - 1  # dernier jeton reel du relevé (pas le padding)
    print(f"\nRelevé test ({len(encoded)} jetons): {long_row['comments'][:100]!r}")
    print(f"Position sondée (dernier mot réel, le plus loin du mot n°1) : {probe_position}")
    print("On regarde la feature A CETTE POSITION, avant le pooling global qui agrégerait tout.")

    torch.manual_seed(0)
    shallow_model = ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                              n_layers=3, kernel_size=3, dilated=False, norm="batch", pooling="max")
    diff_shallow = perturbation_test(shallow_model, token_ids, len(vocab), probe_position)
    print(f"Modèle peu profond (RF={shallow_rf} < distance {probe_position}) : la feature à la position {probe_position} change de {diff_shallow:.8f}")

    torch.manual_seed(0)
    deep_model = ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                           n_layers=5, kernel_size=3, dilated=True, norm="batch", pooling="max")
    diff_deep = perturbation_test(deep_model, token_ids, len(vocab), probe_position)
    print(f"Modèle profond   (RF={deep_rf} > distance {probe_position}) : la feature à la position {probe_position} change de {diff_deep:.8f}")

    # --- entrainement complet du nouvel empilement, sans puis avec résidus ---
    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=MAX_LEN)
    test_ds = ShapeTextDataset(test, vocab, label_to_idx, max_len=MAX_LEN)
    test_loader = DataLoader(test_ds, batch_size=512, shuffle=False, collate_fn=make_collate(MAX_LEN))

    print("\n=== Entraînement, empilement profond SANS résidus ===")
    torch.manual_seed(0)
    model_no_res = ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                             n_layers=5, kernel_size=3, dilated=True, norm="batch",
                             residual=False, dropout=0.3, pooling="max")
    hist_no_res = train_model(model_no_res, train_ds, val_ds, epochs=8, batch_size=512,
                               lr=2e-3, max_len=MAX_LEN, early_stop_patience=3)
    acc_no_res = evaluate(model_no_res, test_loader)["accuracy"]
    print(f"Test accuracy (sans résidus): {acc_no_res:.4f}  (phase 3: {PHASE3_TEST_ACC:.4f})")

    print("\n=== Entraînement, empilement profond AVEC résidus ===")
    torch.manual_seed(0)
    model_res = ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                          n_layers=5, kernel_size=3, dilated=True, norm="batch",
                          residual=True, dropout=0.3, pooling="max")
    hist_res = train_model(model_res, train_ds, val_ds, epochs=8, batch_size=512,
                            lr=2e-3, max_len=MAX_LEN, early_stop_patience=3)
    acc_res = evaluate(model_res, test_loader)["accuracy"]
    print(f"Test accuracy (avec résidus): {acc_res:.4f}  (phase 3: {PHASE3_TEST_ACC:.4f})")

    plt.figure(figsize=(8, 5))
    plt.plot(hist_no_res["train_losses"], "o-", label="sans résidus - train")
    plt.plot(hist_no_res["val_losses"], "o--", label="sans résidus - val")
    plt.plot(hist_res["train_losses"], "s-", label="avec résidus - train")
    plt.plot(hist_res["val_losses"], "s--", label="avec résidus - val")
    plt.xlabel("époque")
    plt.ylabel("cross-entropy")
    plt.title("Phase 6 - empilement profond (RF>32), avec vs sans résidus")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase6_profond_residus.png"), dpi=110)
    plt.close()

    print("\n=== Résumé ===")
    print(f"RF peu profond={shallow_rf}  RF profond={deep_rf}  max_len={MAX_LEN}")
    print(f"diff sortie (1er mot changé): peu profond={diff_shallow:.6f}  profond={diff_deep:.6f}")
    print(f"score phase3={PHASE3_TEST_ACC:.4f}  profond sans résidus={acc_no_res:.4f}  profond avec résidus={acc_res:.4f}")


if __name__ == "__main__":
    main()
