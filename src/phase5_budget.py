"""Phase 5 : le budget de calcul.

Reatteindre le score de la phase 3 (val_acc >= 0,5465, meme decoupe, memes
classes) en nettement moins de temps machine. Chaque reglage est teste
isolement, avec son gain et son cout mesures, avant d'etre retenu ou pas
dans le montage final.
"""
import os
import sys
import time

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
from train_shape import ShapeTextDataset, make_collate, evaluate

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

TARGET_VAL_ACC = 0.5465  # meilleure val_acc de la phase 3


def prep(max_len):
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    vocab = Vocab([tokenize(t) for t in train["comments"]], min_freq=2, max_size=8000)
    train_ds = ShapeTextDataset(train, vocab, label_to_idx, max_len=max_len)
    val_ds = ShapeTextDataset(val, vocab, label_to_idx, max_len=max_len)
    return train_ds, val_ds, vocab, classes


def timed_train(model, train_ds, val_ds, epochs, batch_size, lr, max_len):
    """Comme train_shape.train_model, mais garde le temps CUMULE a chaque epoque."""
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                               collate_fn=make_collate(max_len))
    val_loader = DataLoader(val_ds, batch_size=512, shuffle=False,
                             collate_fn=make_collate(max_len))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    cum_times, val_accs = [], []
    t0 = time.time()
    for epoch in range(1, epochs + 1):
        model.train()
        for x, y in train_loader:
            opt.zero_grad()
            logits = model(x)
            loss = loss_fn(logits, y)
            loss.backward()
            opt.step()
        cum_times.append(time.time() - t0)
        val_accs.append(evaluate(model, val_loader)["accuracy"])
        print(f"    epoch {epoch}: t={cum_times[-1]:.1f}s  val_acc={val_accs[-1]:.4f}")
    return cum_times, val_accs


def time_to_target(cum_times, val_accs, target):
    for t, a in zip(cum_times, val_accs):
        if a >= target:
            return t
    return None


def run_config(name, emb=100, channels=100, n_layers=3, max_len=32,
               batch_size=512, lr=2e-3, epochs=5):
    print(f"\n--- {name} ---")
    train_ds, val_ds, vocab, classes = prep(max_len)
    torch.manual_seed(0)
    model = ShapeCNN(vocab_size=len(vocab), n_classes=len(classes), emb_dim=emb,
                      channels=channels, n_layers=n_layers, kernel_size=3,
                      norm="batch", dropout=0.3, pooling="max")
    n_params = sum(p.numel() for p in model.parameters())
    cum_times, val_accs = timed_train(model, train_ds, val_ds, epochs, batch_size, lr, max_len)
    t_target = time_to_target(cum_times, val_accs, TARGET_VAL_ACC)
    return {
        "name": name, "cum_times": cum_times, "val_accs": val_accs,
        "n_params": n_params, "t_target": t_target, "best_acc": max(val_accs),
    }


def main():
    results = {}

    # baseline : config de la phase 3 (deja mesuree : ~26s/epoque, cible
    # atteinte a l'epoque 7 ~ 182s). On rejoue ici sur le meme nombre
    # d'epoques pour avoir des points de temps comparables sur CETTE machine.
    results["baseline"] = run_config("Baseline (phase 3)", emb=100, channels=100,
                                      n_layers=3, max_len=32, batch_size=512, lr=2e-3, epochs=10)

    # Reglage 1, isole : batch plus grand (moins d'allers-retours Python/optim)
    results["batch1024"] = run_config("Reglage 1 : batch_size 512 -> 1024", emb=100,
                                       channels=100, n_layers=3, max_len=32,
                                       batch_size=1024, lr=2e-3, epochs=6)

    # Reglage 2, isole (a partir du meilleur point precedent) : longueur max reduite
    results["maxlen20"] = run_config("Reglage 2 : max_len 32 -> 20", emb=100,
                                      channels=100, n_layers=3, max_len=20,
                                      batch_size=512, lr=2e-3, epochs=6)

    # Reglage 3, isole : un modele plus etroit (moins de canaux)
    results["narrow"] = run_config("Reglage 3 : channels/emb 100 -> 48", emb=48,
                                    channels=48, n_layers=3, max_len=32,
                                    batch_size=512, lr=2e-3, epochs=6)

    # Reglage 4, isole : taux d'apprentissage plus eleve (convergence plus rapide)
    results["highlr"] = run_config("Reglage 4 : lr 2e-3 -> 4e-3", emb=100,
                                    channels=100, n_layers=3, max_len=32,
                                    batch_size=512, lr=4e-3, epochs=6)

    # Tentative de montage "tout cumule" : les 3 reglages qui accelerent
    # chaque epoque, empiles. Sert de contre-exemple : voir le resume.
    results["combo_naif"] = run_config("Combo naif (batch1024+maxlen20+narrow)", emb=48,
                                        channels=48, n_layers=3, max_len=20,
                                        batch_size=1024, lr=4e-3, epochs=6)

    # Montage final retenu : UN SEUL reglage change par rapport a la phase 3
    # (le seul qui a isolement atteint la cible plus vite), pousse jusqu'a
    # convergence pour une comparaison loyale avec la phase 3.
    print("\n--- Montage final retenu : lr=4e-3 seul, jusqu'a convergence ---")
    final = run_config("Final (lr=4e-3 seul)", emb=100, channels=100, n_layers=3,
                        max_len=32, batch_size=512, lr=4e-3, epochs=10)
    results["final"] = final

    # figure : temps ecoule (pas nombre d'epoques) vs score, ancien/nouveau
    plt.figure(figsize=(8, 5))
    plt.plot(results["baseline"]["cum_times"], results["baseline"]["val_accs"], "o-", label="Ancien montage (phase 3)")
    plt.plot(final["cum_times"], final["val_accs"], "o-", label="Nouveau montage (phase 5)")
    plt.axhline(TARGET_VAL_ACC, color="gray", linestyle="--", label=f"score cible ({TARGET_VAL_ACC})")
    plt.xlabel("temps écoulé (s, CPU, même machine)")
    plt.ylabel("accuracy validation")
    plt.title("Phase 5 - score en fonction du temps écoulé, ancien vs nouveau montage")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase5_temps_vs_score.png"), dpi=110)
    plt.close()

    t_base = results["baseline"]["t_target"]
    t_final = final["t_target"]
    print("\n=== Résumé ===")
    for key, r in results.items():
        print(f"{key:12s} params={r['n_params']:7d}  best_val_acc={r['best_acc']:.4f}  t_cible={r['t_target']}")
    if t_base and t_final:
        print(f"\nFacteur d'accélération pour atteindre {TARGET_VAL_ACC}: {t_base/t_final:.2f}x  ({t_base:.1f}s -> {t_final:.1f}s)")


if __name__ == "__main__":
    main()
