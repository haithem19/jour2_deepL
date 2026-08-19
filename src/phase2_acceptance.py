"""Phase 2 : le test d'acceptation du Bureau.

8 relevés, appris par coeur, jusqu'a ne plus se tromper sur un seul. Aucun
entrainement pleine echelle ne demarre avant que ce test passe.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn

from model import ShapeCNN, collate_batch
from shape_dataset import clean_shape_dataset
from tokenizer import Vocab, tokenize

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

torch.manual_seed(0)


def get_8_examples():
    d, _ = clean_shape_dataset()
    # 8 relevés variés (classes différentes, longueurs différentes)
    picks = []
    seen_shapes = set()
    for _, row in d.sample(frac=1.0, random_state=7).iterrows():
        if row["shape"] not in seen_shapes and len(tokenize(row["comments"])) >= 4:
            picks.append(row)
            seen_shapes.add(row["shape"])
        if len(picks) == 8:
            break
    return picks


def run(log_changes):
    examples = get_8_examples()
    texts = [e["comments"] for e in examples]
    labels_str = [e["shape"] for e in examples]
    classes = sorted(set(labels_str))
    label_to_idx = {c: i for i, c in enumerate(classes)}
    labels = torch.tensor([label_to_idx[s] for s in labels_str])

    vocab = Vocab([tokenize(t) for t in texts], min_freq=1, max_size=2000)
    encoded = [vocab.encode_text(t) for t in texts]
    batch = collate_batch(encoded)

    model = ShapeCNN(vocab_size=len(vocab), n_classes=len(classes),
                      emb_dim=32, channels=32, n_layers=2, kernel_size=3, norm="layer")
    opt = torch.optim.Adam(model.parameters(), lr=5e-3)
    loss_fn = nn.CrossEntropyLoss()

    losses = []
    max_iters = 500
    it = 0
    for it in range(1, max_iters + 1):
        model.train()
        opt.zero_grad()
        logits = model(batch)
        loss = loss_fn(logits, labels)
        loss.backward()
        opt.step()
        losses.append(loss.item())
        preds = logits.argmax(dim=1)
        if (preds == labels).all():
            break

    model.eval()
    with torch.no_grad():
        final_logits = model(batch)
    final_preds = final_logits.argmax(dim=1)
    correct = (final_preds == labels).all().item()

    plt.figure(figsize=(7, 4))
    plt.plot(losses)
    plt.title("Phase 2 - perte sur les 8 relevés (test d'acceptation)")
    plt.xlabel("itération")
    plt.ylabel("cross-entropy")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase2_courbe_perte.png"), dpi=110)
    plt.close()

    print(f"Itérations nécessaires: {it}")
    print(f"Toutes les prédictions correctes: {correct}")
    print("\nPrédiction vs vérité, les 8 relevés:")
    idx_to_class = {i: c for c, i in label_to_idx.items()}
    for i in range(8):
        p = idx_to_class[final_preds[i].item()]
        t = idx_to_class[labels[i].item()]
        mark = "OK" if p == t else "FAUX"
        print(f"  [{mark}] pred={p:10s} vrai={t:10s} texte={texts[i][:60]!r}")

    return correct, it


if __name__ == "__main__":
    correct, it = run(log_changes=True)
    print(f"\nValidé: {correct}")
