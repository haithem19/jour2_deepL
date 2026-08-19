"""Phase 12 : le Conseil demande la facture.

Chronometre le mecanisme de la phase 11 (inchange), sur des sequences de
32, 64, 128, 256 puis 512 jetons synthetiques (aucun temoignage reel
n'atteint 512 mots ; c'est un test de passage a l'echelle du mecanisme,
pas des donnees).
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

from attention_maison import UneTete

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

LENGTHS = [32, 64, 128, 256, 512]
N_REPEATS = 30
VOCAB_SIZE = 2000
DIM = 64


def time_forward(tete, embedding, length, n_repeats=N_REPEATS):
    ids = torch.randint(1, VOCAB_SIZE, (1, length))
    x = embedding(ids)
    # tour de chauffe (evite de mesurer le cout d'initialisation)
    with torch.no_grad():
        for _ in range(3):
            tete(x)
    times = []
    with torch.no_grad():
        for _ in range(n_repeats):
            t0 = time.perf_counter()
            tete(x)
            times.append(time.perf_counter() - t0)
    times.sort()
    median = times[len(times) // 2]
    return median, times


def main():
    torch.manual_seed(0)
    embedding = nn.Embedding(VOCAB_SIZE, DIM)
    tete = UneTete(dim_in=DIM, dim_qk=DIM, dim_v=DIM)

    rows = []
    for L in LENGTHS:
        median, times = time_forward(tete, embedding, L)
        n_cases = L * L
        rows.append((L, median, min(times), max(times), n_cases))
        print(f"L={L:4d}  temps médian={median*1000:.3f} ms  (min={min(times)*1000:.3f} max={max(times)*1000:.3f})  cases matrice={n_cases}")

    print(f"\n{'L':>5s} {'temps médian (ms)':>18s} {'facteur vs précédent':>22s} {'cases matrice':>14s}")
    prev_t = None
    for L, med, mn, mx, n_cases in rows:
        factor = f"{med/prev_t:.2f}x" if prev_t else "-"
        print(f"{L:5d} {med*1000:18.3f} {factor:>22s} {n_cases:14d}")
        prev_t = med

    lengths = [r[0] for r in rows]
    medians_ms = [r[1] * 1000 for r in rows]

    plt.figure(figsize=(7, 5))
    plt.plot(lengths, medians_ms, "o-")
    plt.xlabel("longueur de la séquence (jetons)")
    plt.ylabel("temps médian d'un passage avant (ms)")
    plt.title("Phase 12 - coût de l'attention (1 tête) en fonction de la longueur")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase12_facture.png"), dpi=110)
    plt.close()

    print("\n=== Facteurs de doublement ===")
    for i in range(1, len(rows)):
        L_prev, t_prev = rows[i-1][0], rows[i-1][1]
        L_cur, t_cur = rows[i][0], rows[i][1]
        print(f"{L_prev} -> {L_cur} (x2 la longueur) : temps x{t_cur/t_prev:.2f}, cases x{(L_cur*L_cur)/(L_prev*L_prev):.2f}")


if __name__ == "__main__":
    main()
