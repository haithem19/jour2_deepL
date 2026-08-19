"""Phase 7 : quatre relevés à la fois.

Relance le montage de la phase 6 (profond + résidus) avec un lot de 4, sans
rien changer d'autre : on regarde ce qui casse, puis on corrige en touchant
au MODELE (la normalisation), jamais au lot.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from torch.utils.data import DataLoader

from model import ShapeCNN
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import Vocab, tokenize
from train_shape import ShapeTextDataset, train_model, evaluate, make_collate

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
MAX_LEN = 32
PHASE6_SCORE = 0.5546  # profond + résidus + BatchNorm, lot normal (phase 6)


def build(vocab, classes, norm):
    torch.manual_seed(0)
    return ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                     n_layers=5, kernel_size=3, dilated=True, norm=norm,
                     residual=True, dropout=0.3, pooling="max")


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=8000)

    test_ds = ShapeTextDataset(test, vocab, label_to_idx, max_len=MAX_LEN)
    test_loader = DataLoader(test_ds, batch_size=512, shuffle=False, collate_fn=make_collate(MAX_LEN))

    # lot=4 => ~14 600 lots/epoque sur le jeu complet : le cout Python par lot
    # domine et rend l'experience irrealiste en temps. On sous-echantillonne
    # (le signal cherche est la SIGNATURE du bug, pas le score final) ; la
    # comparaison a lot=512 plus bas, elle, reste sur le jeu complet.
    train_small = train.sample(n=6000, random_state=2).reset_index(drop=True)
    val_small = val.sample(n=1500, random_state=2).reset_index(drop=True)
    train_ds_small = ShapeTextDataset(train_small, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds_small = ShapeTextDataset(val_small, vocab, label_to_idx, max_len=MAX_LEN)

    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=MAX_LEN)

    # --- 1. lot=4, montage inchangé (BatchNorm) : on regarde ce qui casse ---
    print("=== Lot de 4, BatchNorm inchangé (montage de la phase 6) ===")
    model_bn4 = build(vocab, classes, norm="batch")
    hist_bn4 = train_model(model_bn4, train_ds_small, val_ds_small, epochs=4, batch_size=4,
                            lr=2e-3, max_len=MAX_LEN)
    acc_bn4 = evaluate(model_bn4, test_loader)["accuracy"]
    print(f"Test accuracy (BatchNorm, lot=4): {acc_bn4:.4f}  (référence phase 6, lot normal: {PHASE6_SCORE:.4f})")

    # --- 2. correction : LayerNorm par position, indépendante du lot ---
    print("\n=== Lot de 4, corrigé (LayerNorm à la place de BatchNorm) ===")
    model_ln4 = build(vocab, classes, norm="layer")
    hist_ln4 = train_model(model_ln4, train_ds_small, val_ds_small, epochs=4, batch_size=4,
                            lr=2e-3, max_len=MAX_LEN)
    acc_ln4 = evaluate(model_ln4, test_loader)["accuracy"]
    print(f"Test accuracy (LayerNorm, lot=4): {acc_ln4:.4f}")

    # --- 3. le montage corrigé, relancé à la taille de lot de la phase 6 ---
    print("\n=== Montage corrigé (LayerNorm), lot=512, comme la phase 6 ===")
    model_ln_big = build(vocab, classes, norm="layer")
    hist_ln_big = train_model(model_ln_big, train_ds, val_ds, epochs=8, batch_size=512,
                               lr=2e-3, max_len=MAX_LEN, early_stop_patience=3)
    acc_ln_big = evaluate(model_ln_big, test_loader)["accuracy"]
    print(f"Test accuracy (LayerNorm, lot=512): {acc_ln_big:.4f}  (référence BatchNorm, lot=512, phase 6: {PHASE6_SCORE:.4f})")

    # --- 4. batch=1 avec l'ancien montage : que se passe-t-il ? ---
    print("\n=== Curiosité : lot=1, BatchNorm ===")
    model_bn1 = build(vocab, classes, norm="batch")
    try:
        train_model(model_bn1, train_ds_small, val_ds_small, epochs=1, batch_size=1, lr=2e-3,
                    max_len=MAX_LEN, verbose=False)
        print("A tourné sans erreur (rare) - à vérifier au cas par cas.")
    except Exception as e:
        print(f"Échec avec lot=1 : {type(e).__name__}: {e}")

    plt.figure(figsize=(8, 5))
    plt.plot(hist_bn4["train_losses"], "o-", label="BatchNorm, lot=4 (train)")
    plt.plot(hist_bn4["val_losses"], "o--", label="BatchNorm, lot=4 (val)")
    plt.plot(hist_ln4["train_losses"], "s-", label="LayerNorm, lot=4 (train)")
    plt.plot(hist_ln4["val_losses"], "s--", label="LayerNorm, lot=4 (val)")
    plt.xlabel("époque")
    plt.ylabel("cross-entropy")
    plt.title("Phase 7 - lot de 4, avant/après correction (BatchNorm -> LayerNorm)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase7_avant_apres.png"), dpi=110)
    plt.close()

    print("\n=== Résumé ===")
    print(f"BatchNorm lot=4  : {acc_bn4:.4f}")
    print(f"LayerNorm lot=4  : {acc_ln4:.4f}")
    print(f"LayerNorm lot=512: {acc_ln_big:.4f}  (phase 6, BatchNorm lot=512: {PHASE6_SCORE:.4f})")


if __name__ == "__main__":
    main()
