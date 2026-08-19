"""Phase 3 : battre le service statistique.

Trois systemes sur la meme decoupe et les memes classes : le modele le plus
bete (toujours la classe majoritaire), le lineaire du service statistique
(comptages de mots + regression logistique), et mon CNN en PyTorch.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

from model import ShapeCNN
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import Vocab, tokenize
from train_shape import ShapeTextDataset, train_model, evaluate, make_collate
from torch.utils.data import DataLoader

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

torch.manual_seed(0)


def main():
    d, stats = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}

    print(f"Classes retenues: {len(classes)}  |  relevés: train={len(train)} val={len(val)} test={len(test)}")

    # --- 1. le stagiaire : toujours la classe majoritaire ---
    majority_class = train["shape"].value_counts().idxmax()
    maj_preds = [majority_class] * len(test)
    maj_acc = accuracy_score(test["shape"], maj_preds)
    maj_f1 = f1_score(test["shape"], maj_preds, average="macro", zero_division=0)

    # --- 2. le service statistique : comptages de mots + logistique ---
    vectorizer = CountVectorizer(tokenizer=tokenize, lowercase=False, min_df=2, max_features=8000)
    Xtr = vectorizer.fit_transform(train["comments"])
    Xte = vectorizer.transform(test["comments"])
    Xval = vectorizer.transform(val["comments"])
    linear = LogisticRegression(max_iter=1000)
    linear.fit(Xtr, train["shape"])
    lin_preds = linear.predict(Xte)
    lin_acc = accuracy_score(test["shape"], lin_preds)
    lin_f1 = f1_score(test["shape"], lin_preds, average="macro", zero_division=0)

    # perte du lineaire, apprentissage vs validation, pour la figure comparative
    from sklearn.metrics import log_loss
    lin_train_loss = log_loss(train["shape"], linear.predict_proba(Xtr), labels=linear.classes_)
    lin_val_loss = log_loss(val["shape"], linear.predict_proba(Xval), labels=linear.classes_)

    # --- 3. mon CNN PyTorch ---
    MAX_LEN = 32
    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=8000)
    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=MAX_LEN)
    test_ds = ShapeTextDataset(test, vocab, label_to_idx, max_len=MAX_LEN)

    model = ShapeCNN(vocab_size=len(vocab), n_classes=len(classes),
                      emb_dim=100, channels=100, n_layers=3, kernel_size=3,
                      norm="batch", dropout=0.3, pooling="max")
    print("\nEntrainement du CNN:")
    hist = train_model(model, train_ds, val_ds, epochs=12, batch_size=512, lr=2e-3,
                        max_len=MAX_LEN, early_stop_patience=3)

    test_loader = DataLoader(test_ds, batch_size=512, shuffle=False, collate_fn=make_collate(MAX_LEN))
    test_metrics = evaluate(model, test_loader)
    cnn_acc = test_metrics["accuracy"]
    cnn_f1 = f1_score(test_metrics["labels"].numpy(), test_metrics["preds"].numpy(), average="macro", zero_division=0)

    # --- figure : courbes du CNN (l'essai qui compte) ---
    plt.figure(figsize=(7, 4))
    plt.plot(hist["train_losses"], label="perte apprentissage")
    plt.plot(hist["val_losses"], label="perte validation")
    plt.title("Phase 3 - CNN, perte par epoque")
    plt.xlabel("époque")
    plt.ylabel("cross-entropy")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase3_cnn_courbes.png"), dpi=110)
    plt.close()

    print("\n=== Scores (test) ===")
    print(f"{'système':25s} {'accuracy':>10s} {'macro-F1':>10s}")
    print(f"{'stagiaire (majoritaire)':25s} {maj_acc:10.4f} {maj_f1:10.4f}")
    print(f"{'linéaire (mots)':25s} {lin_acc:10.4f} {lin_f1:10.4f}   (loss train={lin_train_loss:.4f} val={lin_val_loss:.4f})")
    print(f"{'CNN (PyTorch)':25s} {cnn_acc:10.4f} {cnn_f1:10.4f}")
    print(f"\nCNN bat le linéaire: {cnn_acc > lin_acc}")
    print(f"Meilleure époque: {hist['best_epoch']}  |  Temps total CNN (CPU): {hist['elapsed_s']:.1f}s")

    return {
        "n_classes": len(classes), "n_train": len(train), "n_val": len(val), "n_test": len(test),
        "maj_acc": maj_acc, "maj_f1": maj_f1,
        "lin_acc": lin_acc, "lin_f1": lin_f1,
        "cnn_acc": cnn_acc, "cnn_f1": cnn_f1,
        "cnn_time_s": hist["elapsed_s"],
    }


if __name__ == "__main__":
    main()
