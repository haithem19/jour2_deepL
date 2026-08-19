"""Phase 4 : le carnet de pannes.

Reprend le montage qui marche (phase 3) et le casse volontairement, trois
fois, une panne a la fois, en remettant tout d'aplomb entre chaque. Jeu
reduit (8000/2000) et peu d'epoques : ce qui compte ici est la signature du
bug, pas le score.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from model import ShapeCNN, collate_batch
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import Vocab, tokenize
from train_shape import ShapeTextDataset, make_collate

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
MAX_LEN = 32


def prep():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    train = train.sample(n=8000, random_state=1).reset_index(drop=True)
    val = val.sample(n=2000, random_state=1).reset_index(drop=True)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=6000)
    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=MAX_LEN)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=MAX_LEN)
    return train_ds, val_ds, vocab, classes, label_to_idx


def new_model(vocab, classes):
    torch.manual_seed(0)
    return ShapeCNN(vocab_size=len(vocab), n_classes=len(classes), emb_dim=64,
                     channels=64, n_layers=3, kernel_size=3, norm="batch",
                     dropout=0.3, pooling="max")


def basic_train(model, train_ds, epochs, lr, do_step=True):
    """Boucle minimale, sans evaluate(), pour isoler la mecanique cassee."""
    loader = DataLoader(train_ds, batch_size=256, shuffle=True, collate_fn=make_collate(MAX_LEN))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()
    epoch_losses = []
    for ep in range(epochs):
        model.train()
        running, n = 0.0, 0
        for x, y in loader:
            opt.zero_grad()
            logits = model(x)
            loss = loss_fn(logits, y)
            loss.backward()
            if do_step:
                opt.step()
            running += loss.item() * len(y)
            n += len(y)
        epoch_losses.append(running / n)
    return epoch_losses


@torch.no_grad()
def accuracy(model, ds, idx_remap=None, force_train_mode=False, batch_size=512):
    if force_train_mode:
        model.train()
    else:
        model.eval()
    loader = DataLoader(ds, batch_size=batch_size, shuffle=(force_train_mode), collate_fn=make_collate(MAX_LEN))
    correct, n = 0, 0
    for x, y in loader:
        logits = model(x)
        preds = logits.argmax(dim=1)
        if idx_remap is not None:
            preds = idx_remap[preds]
        correct += (preds == y).sum().item()
        n += len(y)
    return correct / n


def panne_1_train_eval_mismatch(train_ds, val_ds, vocab, classes):
    model = new_model(vocab, classes)
    basic_train(model, train_ds, epochs=4, lr=2e-3)

    proper = [accuracy(model, val_ds, force_train_mode=False) for _ in range(8)]
    # batch petit -> les statistiques de BatchNorm calculees "a la volee" sur
    # ce batch (au lieu des moyennes glissantes de l'entrainement) deviennent
    # tres instables, et le dropout reste actif : la panne saute aux yeux.
    buggy = [accuracy(model, val_ds, force_train_mode=True, batch_size=8) for _ in range(8)]

    plt.figure(figsize=(7, 4))
    plt.plot(proper, "o-", label="model.eval() (correct)")
    plt.plot(buggy, "o-", label="model.train() oublié pendant l'évaluation")
    plt.title("Panne 1 - même modèle, même données de val, 8 évaluations répétées")
    plt.xlabel("passage d'évaluation n°")
    plt.ylabel("accuracy")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase4_panne1_train_eval.png"), dpi=110)
    plt.close()

    print(f"Panne 1 - accuracy avec eval() (8 passages): {[round(a,3) for a in proper]}")
    print(f"Panne 1 - accuracy sans eval() (8 passages): {[round(a,3) for a in buggy]}")
    return proper, buggy


def panne_2_label_mismatch(train_ds, val_ds, vocab, classes):
    model = new_model(vocab, classes)
    losses = basic_train(model, train_ds, epochs=5, lr=2e-3)

    correct_acc = accuracy(model, val_ds)

    # bug : la table de decodage utilisee a l'evaluation ne correspond plus
    # a celle utilisee pour encoder les labels a l'entrainement (ex: classes
    # retriees differemment cote evaluation).
    n = len(classes)
    rotation = torch.tensor([(i + 1) % n for i in range(n)])  # derangement complet
    buggy_acc = accuracy(model, val_ds, idx_remap=rotation)

    plt.figure(figsize=(7, 4))
    plt.plot(losses, "o-")
    plt.title("Panne 2 - perte d'apprentissage (parfaitement normale)")
    plt.xlabel("époque")
    plt.ylabel("cross-entropy")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase4_panne2_label_mismatch.png"), dpi=110)
    plt.close()

    print(f"Panne 2 - pertes par époque (normales): {[round(l,3) for l in losses]}")
    print(f"Panne 2 - accuracy avec mapping correct: {correct_acc:.4f}")
    print(f"Panne 2 - accuracy avec mapping decalé (bug): {buggy_acc:.4f}  (hasard ~= {1/n:.4f})")
    return losses, correct_acc, buggy_acc


def panne_3_frozen_weights(train_ds, val_ds, vocab, classes):
    model = new_model(vocab, classes)
    losses = basic_train(model, train_ds, epochs=5, lr=2e-3, do_step=False)

    plt.figure(figsize=(7, 4))
    plt.plot(losses, "o-")
    plt.title("Panne 3 - perte figée (optimizer.step() jamais appelé)")
    plt.xlabel("époque")
    plt.ylabel("cross-entropy")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase4_panne3_frozen.png"), dpi=110)
    plt.close()

    print(f"Panne 3 - pertes par époque (figées): {[round(l,3) for l in losses]}")
    return losses


def main():
    train_ds, val_ds, vocab, classes, label_to_idx = prep()

    print("=== Panne 1 : entraînement parfait pendant le fit, bête à l'évaluation ===")
    panne_1_train_eval_mismatch(train_ds, val_ds, vocab, classes)

    print("\n=== Panne 2 : perte propre, prédictions pires que le hasard ===")
    panne_2_label_mismatch(train_ds, val_ds, vocab, classes)

    print("\n=== Panne 3 : perte figée, aucune évolution ===")
    panne_3_frozen_weights(train_ds, val_ds, vocab, classes)


if __name__ == "__main__":
    main()
