"""Phase 13 : deux regards sur le même relevé.

Deux têtes en parallèle (deux jeux independants de Q/K/V), recollées par
une couche linéaire, sur le même relevé. Mesure si elles regardent la
même chose -- avec un cas de contrôle (deux têtes parties identiques) pour
donner un sens au chiffre.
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
from phase10_attention import RELEVE_INDEX, plot_matrix
from tokenizer import Vocab, tokenize


FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def desaccord(poids_a, poids_b):
    """Distance moyenne en variation totale entre les lignes des deux
    matrices : chaque ligne est une distribution de probabilité (elle
    somme a 1), la TV distance (= 0.5 * L1) est la mesure standard pour
    comparer deux distributions, bornee entre 0 (identiques) et 1
    (disjointes)."""
    tv_par_ligne = 0.5 * (poids_a - poids_b).abs().sum(dim=-1)
    return tv_par_ligne.mean().item(), tv_par_ligne


class DeuxTetes(nn.Module):
    def __init__(self, dim_in, dim_qk, dim_v):
        super().__init__()
        self.tete_a = UneTete(dim_in, dim_qk, dim_v)
        self.tete_b = UneTete(dim_in, dim_qk, dim_v)
        self.recombine = nn.Linear(2 * dim_v, dim_in)

    def forward(self, x):
        out_a, poids_a = self.tete_a(x, return_weights=True)
        out_b, poids_b = self.tete_b(x, return_weights=True)
        sortie = self.recombine(torch.cat([out_a, out_b], dim=-1))
        return sortie, poids_a, poids_b


def main():
    torch.manual_seed(0)
    df = load_raw()
    text = df.loc[RELEVE_INDEX, "comments"]
    tokens = tokenize(text)
    print(f"Relevé (index {RELEVE_INDEX}), {len(tokens)} jetons: {tokens}")

    vocab = Vocab([tokens], min_freq=1, max_size=1000)
    ids = torch.tensor([vocab.encode(tokens)])
    emb_dim = 16
    embedding = nn.Embedding(len(vocab), emb_dim)
    x = embedding(ids)

    # --- cas reel : deux tetes initialisees independamment ---
    deux_tetes = DeuxTetes(dim_in=emb_dim, dim_qk=16, dim_v=16)
    sortie, poids_a, poids_b = deux_tetes(x)
    poids_a, poids_b = poids_a[0], poids_b[0]
    tv_moyen, tv_par_ligne = desaccord(poids_a, poids_b)
    print(f"\nDésaccord (TV distance moyenne) entre tête A et tête B : {tv_moyen:.4f}")

    # --- cas de controle : deux tetes qui PARTENT identiques (poids copies) ---
    controle = DeuxTetes(dim_in=emb_dim, dim_qk=16, dim_v=16)
    controle.tete_b.load_state_dict(controle.tete_a.state_dict())
    _, poids_a_ctrl, poids_b_ctrl = controle(x)
    poids_a_ctrl, poids_b_ctrl = poids_a_ctrl[0], poids_b_ctrl[0]
    tv_ctrl, _ = desaccord(poids_a_ctrl, poids_b_ctrl)
    print(f"Désaccord de contrôle (deux têtes parties identiques) : {tv_ctrl:.2e}  (attendu : ~0, bruit flottant)")

    plot_matrix(poids_a.detach().numpy(), tokens,
                os.path.join(FIG_DIR, "phase13_tete_a.png"), "Phase 13 - tête A")
    plot_matrix(poids_b.detach().numpy(), tokens,
                os.path.join(FIG_DIR, "phase13_tete_b.png"), "Phase 13 - tête B")

    print(f"\nRésumé: désaccord têtes A/B = {tv_moyen:.4f}  |  désaccord de contrôle = {tv_ctrl:.2e}  (indiscernable de zéro : ordres de grandeur en dessous)")


if __name__ == "__main__":
    main()
