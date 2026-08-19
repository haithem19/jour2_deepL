"""Phase 16 : faire entrer le tout dans le vaisseau.

Compresse le classifieur emprunté (DistilBERT + LoRA, phase 14, le régime
retenu). Marge de score annoncée AVANT toute optimisation (ligne datée par
le commit qui l'introduit, jamais réécrite après coup). Deux mesures avant/
après, même protocole, même machine : poids sur disque, latence d'une
réponse unique, débit (réponses/seconde) -- les deux ne varient pas
ensemble, les deux sont rendues.
"""
import copy
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from borrowed_model import BorrowedClassifier, LoRALinear, apply_lora, get_tokenizer
from forbidden_words import mask_text
from phase14_cerveau_emprunte import BertShapeDataset, evaluate
from shape_dataset import clean_shape_dataset, split_dataset

MAX_LEN = 32
CKPT_DIR = os.path.join(os.path.dirname(__file__), "..", "models_cache")
os.makedirs(CKPT_DIR, exist_ok=True)

# ============================================================
# MARGE ANNONCEE AVANT TOUTE OPTIMISATION (phrase figee par ce commit) :
# on accepte de perdre au maximum 0,02 d'accuracy (2 points) par rapport
# au regime LoRA de la phase 14 (0,3178) pour obtenir un systeme plus
# leger et plus rapide. En dessous de 0,2978, l'optimisation est rejetee.
# ============================================================
SCORE_AVANT = 0.3178
MARGE_ACCEPTEE = 0.02
SCORE_PLANCHER = SCORE_AVANT - MARGE_ACCEPTEE


def merge_lora(model):
    """Fusionne chaque LoRALinear en une couche lineaire standard
    (W' = W + scale * A @ B) : le resultat n'a plus besoin de porter A/B a
    part, c'est un DistilBERT ordinaire, pret a etre quantifie/exporte."""
    for layer in model.backbone.transformer.layer:
        for name in ["q_lin", "v_lin"]:
            mod = getattr(layer.attention, name)
            if isinstance(mod, LoRALinear):
                merged = nn.Linear(mod.base.in_features, mod.base.out_features)
                with torch.no_grad():
                    delta = mod.scale * (mod.A @ mod.B)
                    merged.weight.copy_(mod.base.weight + delta.t())
                    merged.bias.copy_(mod.base.bias)
                setattr(layer.attention, name, merged)
    return model


def disk_size_mb(model, path):
    torch.save(model.state_dict(), path)
    size = os.path.getsize(path) / (1024 ** 2)
    return size


@torch.no_grad()
def measure_latency(model, single_example, n_repeats=30):
    model.eval()
    ids, mask = single_example
    for _ in range(3):
        model(ids, mask)
    times = []
    for _ in range(n_repeats):
        t0 = time.perf_counter()
        model(ids, mask)
        times.append(time.perf_counter() - t0)
    times.sort()
    return times[len(times) // 2]


@torch.no_grad()
def measure_throughput(model, loader, seconds_budget=None):
    model.eval()
    n = 0
    t0 = time.perf_counter()
    for ids, mask, y in loader:
        model(ids, mask)
        n += len(y)
    elapsed = time.perf_counter() - t0
    return n / elapsed


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}
    test = test.assign(comments=test["comments"].map(mask_text))
    train = train.assign(comments=train["comments"].map(mask_text))

    tokenizer = get_tokenizer()
    test_ds = BertShapeDataset(test, tokenizer, label_to_idx)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False)
    single = (test_ds.input_ids[:1], test_ds.attention_mask[:1])

    print(f"Marge annoncée avant optimisation : {MARGE_ACCEPTEE} (plancher {SCORE_PLANCHER:.4f})")

    print("\nRéentraînement du régime LoRA (phase 14, mêmes réglages)...")
    torch.manual_seed(0)
    train_small = train.sample(n=4000, random_state=3).reset_index(drop=True)
    val_small = val.sample(n=800, random_state=3).reset_index(drop=True)
    train_ds = BertShapeDataset(train_small, tokenizer, label_to_idx)
    val_ds = BertShapeDataset(val_small, tokenizer, label_to_idx)

    model = BorrowedClassifier(len(classes))
    apply_lora(model, r=8, alpha=16)
    params = [{"params": model.classifier.parameters(), "lr": 1e-3}]
    lora_params = [p for n, p in model.named_parameters() if p.requires_grad and "classifier" not in n]
    params.append({"params": lora_params, "lr": 1e-3})
    opt = torch.optim.Adam(params)
    loss_fn = nn.CrossEntropyLoss()
    train_loader = DataLoader(train_ds, batch_size=16, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False)
    for epoch in range(3):
        model.train()
        for ids, mask, y in train_loader:
            opt.zero_grad()
            loss = loss_fn(model(ids, mask), y)
            loss.backward()
            opt.step()
        print(f"  époque {epoch+1}: val_acc={evaluate(model, val_loader):.4f}")

    model.eval()
    model = merge_lora(model)

    # --- AVANT optimisation ---
    print("\n=== AVANT (float32, non optimisé) ===")
    acc_before = evaluate(model, test_loader)
    size_before = disk_size_mb(model, os.path.join(CKPT_DIR, "phase16_avant.pt"))
    lat_before = measure_latency(model, single)
    thr_before = measure_throughput(model, test_loader)
    print(f"accuracy={acc_before:.4f}  poids disque={size_before:.1f} Mo  latence 1 requête={lat_before*1000:.1f} ms  débit={thr_before:.1f} relevés/s")

    # --- APRES : quantification dynamique des couches lineaires (int8) ---
    print("\n=== APRÈS (quantification dynamique int8 des couches linéaires) ===")
    model_q = torch.quantization.quantize_dynamic(
        copy.deepcopy(model), {nn.Linear}, dtype=torch.qint8
    )
    acc_after = evaluate(model_q, test_loader)
    size_after = disk_size_mb(model_q, os.path.join(CKPT_DIR, "phase16_apres.pt"))
    lat_after = measure_latency(model_q, single)
    thr_after = measure_throughput(model_q, test_loader)
    print(f"accuracy={acc_after:.4f}  poids disque={size_after:.1f} Mo  latence 1 requête={lat_after*1000:.1f} ms  débit={thr_after:.1f} relevés/s")

    print("\n=== Résumé ===")
    print(f"Score  : {acc_before:.4f} -> {acc_after:.4f}  (chute {acc_before-acc_after:.4f}, plancher accepté {SCORE_PLANCHER:.4f})  {'OK' if acc_after >= SCORE_PLANCHER else 'MARGE DEPASSEE'}")
    print(f"Poids  : {size_before:.1f} Mo -> {size_after:.1f} Mo  (facteur {size_before/size_after:.2f}x)")
    print(f"Latence: {lat_before*1000:.1f} ms -> {lat_after*1000:.1f} ms  (facteur {lat_before/lat_after:.2f}x)")
    print(f"Débit  : {thr_before:.1f} -> {thr_after:.1f} relevés/s  (facteur {thr_after/thr_before:.2f}x)")

    for f in ["phase16_avant.pt", "phase16_apres.pt"]:
        p = os.path.join(CKPT_DIR, f)
        if os.path.exists(p):
            os.remove(p)


if __name__ == "__main__":
    main()
