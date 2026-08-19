"""Phase 9 : rendre des comptes sur trois décisions.

Reprend le modèle de la phase 8 (vocabulaire des formes interdit) et, pour
trois relevés de test (un réussi, un raté, un hésité), affiche quel mot du
témoignage a pesé dans la décision -- par saillance du gradient : le
gradient du score de la classe prédite par rapport a l'embedding de chaque
jeton, une methode d'interpretabilite qui ne suppose aucun mecanisme
d'attention (celui-ci n'existe pas encore, il arrive a l'acte 3).
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from forbidden_words import mask_text
from model import collate_batch
from phase8_mots_interdits import run
from shape_dataset import clean_shape_dataset, split_dataset
from tokenizer import tokenize

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)
MAX_LEN = 32


def saliency(model, token_ids, target_class):
    model.eval()
    emb = model.embedding(token_ids)
    emb.retain_grad()
    x = emb.transpose(1, 2)
    x = model.proj(x)
    for block in model.blocks:
        x = block(x)
    pad_mask = (token_ids != 0).unsqueeze(1).float()
    if model.pooling == "max":
        xf = x.masked_fill(pad_mask == 0, float("-inf"))
        pooled = xf.max(dim=2).values
    else:
        xf = x * pad_mask
        pooled = xf.sum(dim=2) / pad_mask.sum(dim=2).clamp(min=1.0)
    logits = model.classifier(pooled)
    score = logits[0, target_class]
    model.zero_grad(set_to_none=True)
    score.backward()
    sal = emb.grad[0].norm(dim=-1)  # (L,)
    sal = sal / (sal.max() + 1e-9)
    probs = torch.softmax(logits, dim=-1)[0].detach()
    return sal.detach().numpy(), probs


def render_colored(tokens, sal, path, title):
    fig, ax = plt.subplots(figsize=(12, 2.4))
    ax.axis("off")
    ax.set_title(title, fontsize=10, loc="left")
    xpos, ypos, line_w = 0.01, 0.75, 0.0
    for tok, s in zip(tokens, sal):
        w = (len(tok) + 1) * 0.017
        if xpos + w > 0.98:
            xpos = 0.01
            ypos -= 0.35
        color = plt.cm.Reds(0.15 + 0.8 * float(s))
        ax.text(xpos, ypos, tok, fontsize=12, color="black",
                bbox=dict(facecolor=color, edgecolor="none", pad=2.5),
                transform=ax.transAxes)
        xpos += w
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.5, 1)
    plt.tight_layout()
    plt.savefig(path, dpi=110)
    plt.close()


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    idx_to_label = {i: c for c, i in label_to_idx.items()}

    print("Réentraînement du modèle de la phase 8 (vocabulaire interdit)...")
    result = run(train, val, test, classes, label_to_idx, masked=True)
    model, vocab = result["model"], result["vocab"]
    test_masked = test.assign(comments=test["comments"].map(mask_text))

    # prédictions + marges sur tout le test, pour choisir les 3 cas
    model.eval()
    encoded = [vocab.encode_text(t)[:MAX_LEN] or [vocab.stoi["<unk>"]] for t in test_masked["comments"]]
    batch = collate_batch(encoded, max_len=MAX_LEN)
    with torch.no_grad():
        logits = model(batch)
        probs = torch.softmax(logits, dim=-1)
        top2 = probs.topk(2, dim=-1)
    preds = top2.indices[:, 0]
    margins = (top2.values[:, 0] - top2.values[:, 1]).numpy()
    true_idx = torch.tensor([label_to_idx[s] for s in test_masked["shape"]])

    correct_mask = (preds == true_idx).numpy()
    wrong_mask = ~correct_mask

    # cas 1 : réussi, confiance élevée, classe pas microscopique
    big_classes = {c for c in classes if (test["shape"] == c).sum() >= 100}
    idx_correct = next(i for i in np.argsort(-margins) if correct_mask[i] and idx_to_label[true_idx[i].item()] in big_classes)
    # cas 2 : raté
    idx_wrong = next(i for i in np.argsort(-margins) if wrong_mask[i] and idx_to_label[true_idx[i].item()] in big_classes)
    # cas 3 : hésitation maximale (marge minimale) entre deux formes
    idx_hesit = int(np.argmin(margins))

    cases = [("réussi", idx_correct), ("raté", idx_wrong), ("hésitation", idx_hesit)]

    print(f"\n{'cas':12s} {'texte (masqué)':60s} {'vrai':10s} {'pred1':10s} {'pred2':10s} {'marge':>7s}")
    for name, i in cases:
        row = test_masked.iloc[i]
        p1, p2 = idx_to_label[top2.indices[i,0].item()], idx_to_label[top2.indices[i,1].item()]
        print(f"{name:12s} {row['comments'][:58]:60s} {row['shape']:10s} {p1:10s} {p2:10s} {margins[i]:7.3f}")

    for name, i in cases:
        row = test_masked.iloc[i]
        raw_tokens = tokenize(row["comments"])[:MAX_LEN]
        token_ids = collate_batch([vocab.encode(raw_tokens)], max_len=len(raw_tokens))
        pred_idx = top2.indices[i, 0].item()
        sal, p = saliency(model, token_ids, pred_idx)
        title = (f"[{name}] vrai={row['shape']}  prédit={idx_to_label[pred_idx]} "
                 f"(p={p[pred_idx]:.2f})  2e choix={idx_to_label[top2.indices[i,1].item()]} (p={p[top2.indices[i,1].item()]:.2f})")
        render_colored(raw_tokens, sal, os.path.join(FIG_DIR, f"phase9_{name}.png"), title)
        print(f"\n[{name}] {row['comments']!r}")
        print("  saillance par mot:", list(zip(raw_tokens, [round(float(s), 2) for s in sal])))


if __name__ == "__main__":
    main()
