"""Acte 4 : le cerveau emprunté (DistilBERT) et ses trois régimes
d'utilisation -- gelé (sonde linéaire), partiellement dégelé, et LoRA.
"""
import torch
import torch.nn as nn
from transformers import AutoModel, AutoTokenizer

MODEL_NAME = "distilbert-base-uncased"


class LoRALinear(nn.Module):
    """Enveloppe une couche lineaire geleee avec deux petites matrices
    entrainables (rang r) : sortie = base(x) + scale * (x A) B."""

    def __init__(self, base_linear, r=8, alpha=16):
        super().__init__()
        self.base = base_linear
        for p in self.base.parameters():
            p.requires_grad = False
        in_f, out_f = base_linear.in_features, base_linear.out_features
        self.A = nn.Parameter(torch.randn(in_f, r) * 0.01)
        self.B = nn.Parameter(torch.zeros(r, out_f))
        self.scale = alpha / r

    def forward(self, x):
        return self.base(x) + self.scale * (x @ self.A @ self.B)


class BorrowedClassifier(nn.Module):
    def __init__(self, n_classes, hidden=768):
        super().__init__()
        self.backbone = AutoModel.from_pretrained(MODEL_NAME)
        self.classifier = nn.Linear(hidden, n_classes)

    def forward(self, input_ids, attention_mask):
        out = self.backbone(input_ids=input_ids, attention_mask=attention_mask)
        h = out.last_hidden_state  # (batch, L, hidden)
        mask = attention_mask.unsqueeze(-1).float()
        pooled = (h * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)
        return self.classifier(pooled)


def freeze_backbone(model):
    for p in model.backbone.parameters():
        p.requires_grad = False


def unfreeze_last_n_layers(model, n):
    """Degele les n dernieres couches du transformer (pres de la sortie) et
    laisse les embeddings + premieres couches (pres de l'entree) gelees."""
    freeze_backbone(model)
    n_layers = len(model.backbone.transformer.layer)
    for i in range(n_layers - n, n_layers):
        for p in model.backbone.transformer.layer[i].parameters():
            p.requires_grad = True


def apply_lora(model, r=8, alpha=16):
    """Remplace q_lin/v_lin de chaque couche par une version LoRA, gele le
    reste du backbone."""
    freeze_backbone(model)
    for layer in model.backbone.transformer.layer:
        layer.attention.q_lin = LoRALinear(layer.attention.q_lin, r=r, alpha=alpha)
        layer.attention.v_lin = LoRALinear(layer.attention.v_lin, r=r, alpha=alpha)


def trainable_param_groups(model, head_lr, backbone_lr):
    """Deux groupes de taux d'apprentissage : la tete (toujours entrainee
    vite) et le backbone degele (plus lentement, il ne faut pas casser ce
    qui a ete appris sur des mois de donnees terriennes)."""
    head_params = list(model.classifier.parameters())
    backbone_params = [p for p in model.backbone.parameters() if p.requires_grad]
    groups = [{"params": head_params, "lr": head_lr}]
    if backbone_params:
        groups.append({"params": backbone_params, "lr": backbone_lr})
    return groups


def count_trainable(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def get_tokenizer():
    return AutoTokenizer.from_pretrained(MODEL_NAME)
