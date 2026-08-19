"""Phase 10 : chaque mot interroge les autres.

Un vrai relevé, contenant un pronom (it -> object), passé dans le
mécanisme à une tête codé à la main. Affiche la matrice des poids,
vérifiée : chaque ligne somme à un, la sortie a la forme de l'entrée.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn

from attention_maison import UneTete
from data_utils import load_raw
from tokenizer import Vocab, tokenize

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

RELEVE_INDEX = 99  # "Object silently traveled ... It was V shaped ..." (it -> object)


def plot_matrix(weights, tokens, path, title):
    n = len(tokens)
    fig, ax = plt.subplots(figsize=(0.55 * n + 2, 0.55 * n + 2))
    im = ax.imshow(weights, cmap="viridis", vmin=0, vmax=weights.max())
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(tokens, rotation=90, fontsize=9)
    ax.set_yticklabels(tokens, fontsize=9)
    ax.set_xlabel("mot regardé (étiquette / contenu)")
    ax.set_ylabel("mot qui pose la question")
    ax.set_title(title, fontsize=10)
    for i in range(n):
        for j in range(n):
            ax.text(j, i, f"{weights[i, j]:.2f}", ha="center", va="center",
                     color="white" if weights[i, j] < weights.max() * 0.6 else "black", fontsize=6)
    fig.colorbar(im, ax=ax, shrink=0.8)
    plt.tight_layout()
    plt.savefig(path, dpi=110)
    plt.close()


def main():
    torch.manual_seed(0)
    df = load_raw()
    text = df.loc[RELEVE_INDEX, "comments"]
    tokens = tokenize(text)
    print(f"Relevé (index {RELEVE_INDEX}): {text!r}")
    print(f"{len(tokens)} jetons: {tokens}")

    vocab = Vocab([tokens], min_freq=1, max_size=1000)
    ids = torch.tensor([vocab.encode(tokens)])

    emb_dim = 16
    embedding = nn.Embedding(len(vocab), emb_dim)
    tete = UneTete(dim_in=emb_dim, dim_qk=16, dim_v=16)

    x = embedding(ids)
    sortie, poids = tete(x, return_weights=True)

    poids_np = poids[0].detach().numpy()
    row_sums = poids_np.sum(axis=1)
    print(f"\nSomme de chaque ligne (doit valoir 1): min={row_sums.min():.6f} max={row_sums.max():.6f}")
    print(f"Forme entrée: {tuple(x.shape)}  Forme sortie: {tuple(sortie.shape)}  identiques: {x.shape == sortie.shape}")

    idx_it = tokens.index("it")
    idx_object = tokens.index("object")
    print(f"\nPronom 'it' en position {idx_it}, antécédent 'object' en position {idx_object}")
    print(f"Poids['it' -> 'object'] = {poids_np[idx_it, idx_object]:.4f}  (modèle non entraîné : valeur non significative, seul l'EMPLACEMENT compte ici)")
    print(f"Ligne complète de 'it': {dict(zip(tokens, poids_np[idx_it].round(3)))}")

    plot_matrix(poids_np, tokens, os.path.join(FIG_DIR, "phase10_matrice_attention.png"),
                f"Phase 10 - poids d'attention (1 tête, non entraînée) - relevé #{RELEVE_INDEX}")

    print(f"\nValidé: lignes somment à 1 = {bool(abs(row_sums - 1).max() < 1e-5)}, forme préservée = {x.shape == sortie.shape}")


if __name__ == "__main__":
    main()
