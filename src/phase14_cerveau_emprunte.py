"""Phase 14 : le cerveau emprunté, et sa facture.

DistilBERT (66,4M paramètres, libre, "petit" pour un modèle de langue),
sur la même tâche (comments -> shape, vocabulaire des formes interdit),
la même découpe, les mêmes classes que la phase 8 -- qui devient la ligne
de référence. Trois régimes : gelé (sonde linéaire), partiellement dégelé,
LoRA.
"""
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

import psutil
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

from borrowed_model import (BorrowedClassifier, apply_lora, count_trainable,
                             freeze_backbone, get_tokenizer, trainable_param_groups,
                             unfreeze_last_n_layers)
from forbidden_words import mask_text
from shape_dataset import clean_shape_dataset, split_dataset

MAX_LEN = 32
PHASE8_REF_ACC = 0.3591  # phase 8, vocabulaire des formes interdit, notre CNN
PROCESS = psutil.Process(os.getpid())


class BertShapeDataset(Dataset):
    def __init__(self, df, tokenizer, label_to_idx):
        enc = tokenizer(list(df["comments"]), max_length=MAX_LEN, truncation=True,
                         padding="max_length", return_tensors="pt")
        self.input_ids = enc["input_ids"]
        self.attention_mask = enc["attention_mask"]
        self.labels = torch.tensor([label_to_idx[s] for s in df["shape"]])

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return self.input_ids[idx], self.attention_mask[idx], self.labels[idx]


@torch.no_grad()
def evaluate(model, loader):
    model.eval()
    correct, n = 0, 0
    for ids, mask, y in loader:
        logits = model(ids, mask)
        correct += (logits.argmax(-1) == y).sum().item()
        n += len(y)
    return correct / n


def rss_mb():
    return PROCESS.memory_info().rss / (1024 ** 2)


def run_regime(name, configure_fn, train_ds, val_ds, test_ds, n_classes, epochs=2,
                head_lr=1e-3, backbone_lr=2e-5, batch_size=16):
    print(f"\n=== Régime : {name} ===")
    model = BorrowedClassifier(n_classes)
    configure_fn(model)
    n_trainable = count_trainable(model)
    n_total = sum(p.numel() for p in model.parameters())
    print(f"Paramètres entraînables : {n_trainable:,} / {n_total:,} ({100*n_trainable/n_total:.2f}%)")

    groups = trainable_param_groups(model, head_lr, backbone_lr)
    opt = torch.optim.Adam(groups)
    loss_fn = nn.CrossEntropyLoss()

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False)
    test_loader = DataLoader(test_ds, batch_size=64, shuffle=False)

    mem_before = rss_mb()
    step_times = []
    t0 = time.time()
    for epoch in range(1, epochs + 1):
        model.train()
        running, n_seen = 0.0, 0
        for ids, mask, y in train_loader:
            t_step = time.time()
            opt.zero_grad()
            logits = model(ids, mask)
            loss = loss_fn(logits, y)
            loss.backward()
            opt.step()
            step_times.append(time.time() - t_step)
            running += loss.item() * len(y)
            n_seen += len(y)
        val_acc = evaluate(model, val_loader)
        print(f"  époque {epoch}: train_loss={running/n_seen:.4f}  val_acc={val_acc:.4f}")
    train_time = time.time() - t0
    mem_after = rss_mb()

    test_acc = evaluate(model, test_loader)

    ckpt_path = f"_tmp_ckpt_{name}.pt"
    # on ne sauvegarde que les tenseurs realement entraines (requires_grad=True)
    trainable_names = {n for n, p in model.named_parameters() if p.requires_grad}
    trainable_state = {k: v for k, v in model.state_dict().items() if k in trainable_names}
    torch.save(trainable_state, ckpt_path)
    ckpt_size_mb = os.path.getsize(ckpt_path) / (1024 ** 2)
    os.remove(ckpt_path)

    avg_step_ms = sum(step_times) / len(step_times) * 1000
    print(f"Test accuracy: {test_acc:.4f}  (référence phase 8: {PHASE8_REF_ACC:.4f})")
    print(f"Temps d'entraînement: {train_time:.1f}s  |  temps moyen/pas: {avg_step_ms:.1f}ms")
    print(f"Mémoire RSS avant/après: {mem_before:.0f} Mo -> {mem_after:.0f} Mo (delta {mem_after-mem_before:.0f} Mo)")
    print(f"Poids à sauvegarder (paramètres entraînables seulement): {ckpt_size_mb:.2f} Mo")

    return {
        "name": name, "n_trainable": n_trainable, "n_total": n_total,
        "test_acc": test_acc, "train_time_s": train_time, "avg_step_ms": avg_step_ms,
        "mem_delta_mb": mem_after - mem_before, "ckpt_size_mb": ckpt_size_mb,
    }


def main():
    d, _ = clean_shape_dataset()
    train, val, test = split_dataset(d, seed=0)
    classes = sorted(d["shape"].unique())
    label_to_idx = {c: i for i, c in enumerate(classes)}

    # meme interdiction du vocabulaire des formes que la phase 8
    train = train.assign(comments=train["comments"].map(mask_text))
    val = val.assign(comments=val["comments"].map(mask_text))
    test = test.assign(comments=test["comments"].map(mask_text))

    # sous-echantillon d'entrainement : DistilBERT sur CPU est ~50-100x plus
    # cher par exemple qu'un CNN maison. Le test, lui, reste ENTIER pour une
    # comparaison loyale au score de reference de la phase 8.
    train_small = train.sample(n=4000, random_state=3).reset_index(drop=True)
    val_small = val.sample(n=800, random_state=3).reset_index(drop=True)
    print(f"Sous-échantillon d'entraînement: {len(train_small)}  |  val: {len(val_small)}  |  test (entier): {len(test)}")

    tokenizer = get_tokenizer()
    train_ds = BertShapeDataset(train_small, tokenizer, label_to_idx)
    val_ds = BertShapeDataset(val_small, tokenizer, label_to_idx)
    test_ds = BertShapeDataset(test, tokenizer, label_to_idx)

    results = {}
    torch.manual_seed(0)
    results["gelé"] = run_regime("gele", freeze_backbone, train_ds, val_ds, test_ds, len(classes), epochs=3)

    torch.manual_seed(0)
    results["partiel"] = run_regime("partiel_2couches", lambda m: unfreeze_last_n_layers(m, 2),
                                     train_ds, val_ds, test_ds, len(classes), epochs=2,
                                     head_lr=1e-3, backbone_lr=2e-5)

    torch.manual_seed(0)
    results["lora"] = run_regime("lora", lambda m: apply_lora(m, r=8, alpha=16),
                                  train_ds, val_ds, test_ds, len(classes), epochs=3,
                                  head_lr=1e-3, backbone_lr=1e-3)

    print("\n=== Tableau récapitulatif ===")
    print(f"{'régime':10s} {'params entr.':>14s} {'test acc':>9s} {'temps (s)':>10s} {'ms/pas':>8s} {'mem (Mo)':>9s} {'poids (Mo)':>11s}")
    for r in results.values():
        print(f"{r['name']:10s} {r['n_trainable']:14,d} {r['test_acc']:9.4f} {r['train_time_s']:10.1f} {r['avg_step_ms']:8.1f} {r['mem_delta_mb']:9.0f} {r['ckpt_size_mb']:11.2f}")


if __name__ == "__main__":
    main()
