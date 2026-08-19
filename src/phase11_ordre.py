"""Phase 11 : le Conseil mélange vos mots.

Prouve que le mécanisme de la phase 10 est aveugle a l'ordre (une phrase
est un sac de mots pour lui), puis corrige en ajoutant un encodage de
position AUX VECTEURS D'ENTREE -- le mecanisme du tableau (UneTete) ne
change pas d'une ligne.
"""
import os
import random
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


def run_once(tete, embedding, pos_embedding, ids, use_position):
    x = embedding(ids)
    if use_position:
        L = ids.shape[1]
        positions = torch.arange(L).unsqueeze(0)
        x = x + pos_embedding(positions)
    sortie, poids = tete(x, return_weights=True)
    return sortie[0], poids[0]


def ecart_ordre(tete, embedding, pos_embedding, ids, perm, use_position):
    sortie_orig, poids_orig = run_once(tete, embedding, pos_embedding, ids, use_position)

    perm_t = torch.tensor(perm)
    ids_shuffled = ids[:, perm_t]
    sortie_shuffled, poids_shuffled = run_once(tete, embedding, pos_embedding, ids_shuffled, use_position)

    # realigner : la ligne i du sorti_shuffled correspond au mot original perm[i]
    sortie_realigned = torch.zeros_like(sortie_orig)
    sortie_realigned[perm_t] = sortie_shuffled

    ecart_par_mot = (sortie_orig - sortie_realigned).norm(dim=-1).detach()
    return ecart_par_mot, poids_orig, poids_shuffled, sortie_realigned


def main():
    torch.manual_seed(0)
    random.seed(0)

    df = load_raw()
    text = df.loc[RELEVE_INDEX, "comments"]
    tokens = tokenize(text)
    L = len(tokens)
    print(f"Relevé (index {RELEVE_INDEX}), {L} jetons: {tokens}")

    vocab = Vocab([tokens], min_freq=1, max_size=1000)
    ids = torch.tensor([vocab.encode(tokens)])

    emb_dim = 16
    embedding = nn.Embedding(len(vocab), emb_dim)
    pos_embedding = nn.Embedding(64, emb_dim)
    tete = UneTete(dim_in=emb_dim, dim_qk=16, dim_v=16)

    perm = list(range(L))
    random.shuffle(perm)
    print(f"Permutation tirée: {perm}")
    print(f"Phrase mélangée: {[tokens[p] for p in perm]}")

    # --- AVANT : sans encodage de position ---
    ecart_avant, poids_orig_avant, poids_shuf_avant, _ = ecart_ordre(
        tete, embedding, pos_embedding, ids, perm, use_position=False)
    print(f"\n=== AVANT (pas d'encodage de position) ===")
    print(f"Écart par mot (norme L2, sortie correcte vs sortie mélangée réalignée):")
    print({tokens[i]: round(float(ecart_avant[i]), 8) for i in range(L)})
    print(f"Écart max: {ecart_avant.max().item():.8f}  (attendu: ~0)")

    # --- APRES : avec encodage de position ---
    ecart_apres, poids_orig_apres, poids_shuf_apres, _ = ecart_ordre(
        tete, embedding, pos_embedding, ids, perm, use_position=True)
    print(f"\n=== APRÈS (encodage de position ajouté aux vecteurs d'entrée) ===")
    print(f"Écart par mot:")
    print({tokens[i]: round(float(ecart_apres[i]), 4) for i in range(L)})
    print(f"Écart max: {ecart_apres.max().item():.4f}  (attendu: nettement > 0)")

    plot_matrix(poids_orig_avant.detach().numpy(), tokens,
                os.path.join(FIG_DIR, "phase11_matrice_avant.png"),
                "Phase 11 - AVANT encodage de position (phrase correcte)")
    plot_matrix(poids_orig_apres.detach().numpy(), tokens,
                os.path.join(FIG_DIR, "phase11_matrice_apres.png"),
                "Phase 11 - APRÈS encodage de position (phrase correcte)")

    print(f"\nRésumé: écart max avant = {ecart_avant.max().item():.8f}, écart max après = {ecart_apres.max().item():.4f}")


if __name__ == "__main__":
    main()
