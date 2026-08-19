"""Modele pour la tache comments -> shape (acte 2).

Un empilement de convolutions 1D : toutes les positions du texte sont
traitees de front (pas de récurrence), ce que la salle des calculs exigera
explicitement a partir de la phase 6. La normalisation est parametrable
(`norm='batch'` ou `norm='layer'`) parce que la phase 7 demande de changer
ce point precis sans toucher au reste.
"""
import torch
import torch.nn as nn


class ChannelNorm(nn.Module):
    """LayerNorm applique sur l'axe des canaux d'un tenseur (batch, C, L)."""

    def __init__(self, channels):
        super().__init__()
        self.ln = nn.LayerNorm(channels)

    def forward(self, x):
        # x: (batch, C, L) -> normaliser sur C pour chaque position L, independamment du batch
        x = x.transpose(1, 2)          # (batch, L, C)
        x = self.ln(x)
        return x.transpose(1, 2)       # (batch, C, L)


def make_norm(norm, channels):
    if norm == "batch":
        return nn.BatchNorm1d(channels)
    if norm == "layer":
        return ChannelNorm(channels)
    if norm == "none":
        return nn.Identity()
    raise ValueError(norm)


class ConvBlock(nn.Module):
    def __init__(self, channels, kernel_size, dilation, norm="batch", residual=False):
        super().__init__()
        pad = (kernel_size - 1) * dilation // 2
        self.conv = nn.Conv1d(channels, channels, kernel_size, padding=pad, dilation=dilation)
        self.norm = make_norm(norm, channels)
        self.act = nn.ReLU()
        self.residual = residual

    def forward(self, x):
        out = self.conv(x)
        out = self.norm(out)
        out = self.act(out)
        if self.residual:
            out = out + x
        return out


class ShapeCNN(nn.Module):
    def __init__(self, vocab_size, n_classes, emb_dim=64, channels=64,
                 n_layers=3, kernel_size=3, dilated=False, norm="batch",
                 residual=False, dropout=0.1, pooling="mean"):
        super().__init__()
        self.pooling = pooling
        self.embedding = nn.Embedding(vocab_size, emb_dim, padding_idx=0)
        self.proj = nn.Conv1d(emb_dim, channels, kernel_size=1)
        dilations = [2 ** i if dilated else 1 for i in range(n_layers)]
        self.blocks = nn.ModuleList([
            ConvBlock(channels, kernel_size, d, norm=norm, residual=residual)
            for d in dilations
        ])
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(channels, n_classes)
        self.kernel_size = kernel_size
        self.dilations = dilations

    def forward_features(self, token_ids):
        """Renvoie les cartes de features PAR POSITION, avant le pooling
        global. C'est ici, et seulement ici, que le champ de vision de
        chaque position (son receptive field) est visible : le pooling qui
        suit agrege toutes les positions et masque la question."""
        x = self.embedding(token_ids)          # (batch, seq_len, emb_dim)
        x = x.transpose(1, 2)                  # (batch, emb_dim, seq_len)
        x = self.proj(x)                       # (batch, channels, seq_len)
        for block in self.blocks:
            x = block(x)
        return x                               # (batch, channels, seq_len)

    def forward(self, token_ids, lengths=None):
        # token_ids: (batch, seq_len)
        x = self.forward_features(token_ids)
        pad_mask = (token_ids != 0).unsqueeze(1).float()  # (batch,1,seq_len)
        if self.pooling == "max":
            x = x.masked_fill(pad_mask == 0, float("-inf"))
            pooled = x.max(dim=2).values
        else:
            x = x * pad_mask
            summed = x.sum(dim=2)
            counts = pad_mask.sum(dim=2).clamp(min=1.0)
            pooled = summed / counts            # moyenne sur les positions non-pad
        pooled = self.dropout(pooled)
        return self.classifier(pooled)

    def receptive_field(self):
        """Etendue (en jetons) vue par une sortie apres la pile de convolutions."""
        rf = 1
        for d in self.dilations:
            rf += (self.kernel_size - 1) * d
        return rf


def collate_batch(encoded_list, max_len=None):
    """Pad une liste de listes d'ids vers un tenseur (batch, max_len)."""
    if max_len is None:
        max_len = max(len(e) for e in encoded_list)
    batch = torch.zeros(len(encoded_list), max_len, dtype=torch.long)
    for i, e in enumerate(encoded_list):
        L = min(len(e), max_len)
        batch[i, :L] = torch.tensor(e[:L], dtype=torch.long)
    return batch
