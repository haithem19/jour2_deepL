"""Le mecanisme du tableau (acte 3), code a la main.

Rien ici ne vient d'un bloc tout pret : seulement des tenseurs, des
produits matriciels, un softmax et des couches lineaires (nn.Linear,
nn.Embedding). Reutilise par les phases 10 a 13.
"""
import math

import torch
import torch.nn as nn


class UneTete(nn.Module):
    """Une seule tete : chaque mot fabrique une question, une etiquette et
    un contenu, se compare a tous les autres, et se reconstruit comme un
    melange pondere des contenus."""

    def __init__(self, dim_in, dim_qk, dim_v):
        super().__init__()
        self.Wq = nn.Linear(dim_in, dim_qk, bias=False)
        self.Wk = nn.Linear(dim_in, dim_qk, bias=False)
        self.Wv = nn.Linear(dim_in, dim_v, bias=False)
        self.dim_qk = dim_qk

    def forward(self, x, return_weights=False):
        # x: (batch, seq_len, dim_in)
        q = self.Wq(x)  # question de chaque mot
        k = self.Wk(x)  # etiquette de chaque mot
        v = self.Wv(x)  # contenu de chaque mot

        scores = q @ k.transpose(-2, -1) / math.sqrt(self.dim_qk)  # (batch, L, L)
        poids = torch.softmax(scores, dim=-1)
        sortie = poids @ v  # (batch, L, dim_v)

        if return_weights:
            return sortie, poids
        return sortie
