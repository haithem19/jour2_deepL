"""Phase 8 : le Conseil a lu trois relevés.

Interdit a la machine le vocabulaire des formes (et ses variantes), prouve
que l'interdiction est effective (compte a zero, calcule par le code), puis
réentraîne a l'identique et rend la chute -- score global ET score par
classe, les deux résumés, parce qu'ils racontent deux histoires
différentes ici.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from sklearn.metrics import f1_score, accuracy_score
from torch.utils.data import DataLoader

from forbidden_words import mask_text, count_forbidden, ALL_TERMS
from model import ShapeCNN
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import Vocab, tokenize
from train_shape import ShapeTextDataset, train_model, evaluate, make_collate

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
MAX_LEN = 32


def build_model(vocab, classes):
    torch.manual_seed(0)
    return ShapeCNN(len(vocab), len(classes), emb_dim=100, channels=100,
                     n_layers=5, kernel_size=3, dilated=True, norm="layer",
                     residual=True, dropout=0.3, pooling="max")


def run(train, val, test, classes, label_to_idx, masked, epochs=8):
    if masked:
        train = train.assign(comments=train["comments"].map(mask_text))
        val = val.assign(comments=val["comments"].map(mask_text))
        test = test.assign(comments=test["comments"].map(mask_text))

    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=8000)
    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=MAX_LEN)
    test_ds = ShapeTextDataset(test, vocab, label_to_idx, max_len=MAX_LEN)
    test_loader = DataLoader(test_ds, batch_size=512, shuffle=False, collate_fn=make_collate(MAX_LEN))

    model = build_model(vocab, classes)
    hist = train_model(model, train_ds, val_ds, epochs=epochs, batch_size=512,
                        lr=2e-3, max_len=MAX_LEN, early_stop_patience=3)
    metrics = evaluate(model, test_loader)
    acc = metrics["accuracy"]
    f1_macro = f1_score(metrics["labels"].numpy(), metrics["preds"].numpy(), average="macro", zero_division=0)
    f1_per_class = f1_score(metrics["labels"].numpy(), metrics["preds"].numpy(), average=None,
                             labels=list(range(len(classes))), zero_division=0)
    return {"hist": hist, "acc": acc, "f1_macro": f1_macro, "f1_per_class": f1_per_class,
            "model": model, "vocab": vocab, "test": test, "test_ds": test_ds}


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}

    print(f"{len(ALL_TERMS)} termes interdits (formes + variantes + pluriels + fusions phase 3).")

    # --- preuve d'efficacité : compte de relevés contenant encore un mot interdit ---
    all_comments = pd_concat_comments(train, val, test)
    n_remaining = count_forbidden(all_comments)
    print(f"Relevés contenant encore un mot interdit APRÈS masquage : {n_remaining}  (attendu : 0)")
    assert n_remaining == 0, "le masquage n'est pas complet"

    print("\n=== AVANT (vocabulaire des formes autorisé) ===")
    before = run(train, val, test, classes, label_to_idx, masked=False)
    print(f"accuracy={before['acc']:.4f}  macro-F1={before['f1_macro']:.4f}")

    print("\n=== APRÈS (vocabulaire des formes interdit) ===")
    after = run(train, val, test, classes, label_to_idx, masked=True)
    print(f"accuracy={after['acc']:.4f}  macro-F1={after['f1_macro']:.4f}")

    acc_drop = before["acc"] - after["acc"]
    f1_drop = before["f1_macro"] - after["f1_macro"]
    print(f"\nChute accuracy: {acc_drop:.4f} ({acc_drop/before['acc']*100:.1f}%)")
    print(f"Chute macro-F1: {f1_drop:.4f} ({f1_drop/before['f1_macro']*100:.1f}%)")

    print(f"\n{'classe':12s} {'n_test':>7s} {'F1 avant':>9s} {'F1 après':>9s} {'chute':>7s}")
    class_counts = test["shape"].value_counts()
    rows = []
    for i, c in enumerate(classes):
        f1b, f1a = before["f1_per_class"][i], after["f1_per_class"][i]
        rows.append((c, class_counts.get(c, 0), f1b, f1a, f1b - f1a))
    rows.sort(key=lambda r: -r[4])
    for c, n, f1b, f1a, chute in rows:
        print(f"{c:12s} {n:7d} {f1b:9.4f} {f1a:9.4f} {chute:7.4f}")

    plt.figure(figsize=(10, 6))
    labels_sorted = [r[0] for r in rows]
    x = range(len(labels_sorted))
    plt.bar([i - 0.2 for i in x], [r[2] for r in rows], width=0.4, label="avant (mots autorisés)")
    plt.bar([i + 0.2 for i in x], [r[3] for r in rows], width=0.4, label="après (mots interdits)")
    plt.xticks(x, labels_sorted, rotation=90)
    plt.ylabel("F1 par classe")
    plt.title("Phase 8 - F1 par classe, avant/après interdiction du vocabulaire des formes")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase8_f1_par_classe.png"), dpi=110)
    plt.close()

    plt.figure(figsize=(7, 4))
    plt.bar(["accuracy", "macro-F1"], [before["acc"], before["f1_macro"]], width=0.35,
            label="avant", align="edge")
    plt.bar(["accuracy", "macro-F1"], [after["acc"], after["f1_macro"]], width=-0.35,
            label="après", align="edge")
    plt.title("Phase 8 - deux résumés, deux chutes différentes")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase8_deux_resumes.png"), dpi=110)
    plt.close()


def pd_concat_comments(*dfs):
    out = []
    for df in dfs:
        out.extend(df["comments"].tolist())
    return out


if __name__ == "__main__":
    main()
