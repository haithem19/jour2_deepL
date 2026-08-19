"""Boucle d'entrainement partagee pour le classifieur comments -> shape.

Reutilisee par les phases 3, 4, 5, 6, 7 (acte 2) avec des variantes de
modele/optimiseur/batch. Rend systematiquement les deux courbes (perte
apprentissage + perte validation) exigees a chaque essai.
"""
import time

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

from model import collate_batch
from tokenizer import tokenize


class ShapeTextDataset(Dataset):
    def __init__(self, df, vocab, label_to_idx, max_len=40):
        self.encoded = [vocab.encode_text(t)[:max_len] or [vocab.stoi["<unk>"]] for t in df["comments"]]
        self.labels = [label_to_idx[s] for s in df["shape"]]

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        return self.encoded[idx], self.labels[idx]


def make_collate(max_len=40):
    def collate(batch):
        encoded = [b[0] for b in batch]
        labels = torch.tensor([b[1] for b in batch], dtype=torch.long)
        return collate_batch(encoded, max_len=max_len), labels
    return collate


@torch.no_grad()
def evaluate(model, loader):
    model.eval()
    loss_fn = nn.CrossEntropyLoss()
    total_loss, total_correct, total_n = 0.0, 0, 0
    all_preds, all_labels = [], []
    for x, y in loader:
        logits = model(x)
        loss = loss_fn(logits, y)
        total_loss += loss.item() * len(y)
        preds = logits.argmax(dim=1)
        total_correct += (preds == y).sum().item()
        total_n += len(y)
        all_preds.append(preds)
        all_labels.append(y)
    return {
        "loss": total_loss / total_n,
        "accuracy": total_correct / total_n,
        "preds": torch.cat(all_preds),
        "labels": torch.cat(all_labels),
    }


def train_model(model, train_ds, val_ds, epochs=4, batch_size=256, lr=1e-3,
                 max_len=40, device="cpu", verbose=True, num_workers=0,
                 early_stop_patience=None):
    model.to(device)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                               collate_fn=make_collate(max_len), num_workers=num_workers)
    val_loader = DataLoader(val_ds, batch_size=512, shuffle=False,
                             collate_fn=make_collate(max_len), num_workers=num_workers)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    train_losses_per_epoch, val_losses_per_epoch, val_accs = [], [], []
    best_acc, best_state, best_epoch, bad_epochs = -1.0, None, 0, 0
    t0 = time.time()
    for epoch in range(1, epochs + 1):
        model.train()
        running, n_seen = 0.0, 0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            opt.zero_grad()
            logits = model(x)
            loss = loss_fn(logits, y)
            loss.backward()
            opt.step()
            running += loss.item() * len(y)
            n_seen += len(y)
        train_loss = running / n_seen
        val_metrics = evaluate(model, val_loader)
        train_losses_per_epoch.append(train_loss)
        val_losses_per_epoch.append(val_metrics["loss"])
        val_accs.append(val_metrics["accuracy"])
        if verbose:
            print(f"  epoch {epoch}: train_loss={train_loss:.4f}  val_loss={val_metrics['loss']:.4f}  val_acc={val_metrics['accuracy']:.4f}")
        if val_metrics["accuracy"] > best_acc:
            best_acc, best_epoch, bad_epochs = val_metrics["accuracy"], epoch, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad_epochs += 1
        if early_stop_patience is not None and bad_epochs >= early_stop_patience:
            if verbose:
                print(f"  arrêt anticipé (pas d'amélioration depuis {bad_epochs} époques)")
            break
    elapsed = time.time() - t0
    if best_state is not None:
        model.load_state_dict(best_state)
    return {
        "train_losses": train_losses_per_epoch,
        "val_losses": val_losses_per_epoch,
        "val_accs": val_accs,
        "elapsed_s": elapsed,
        "best_epoch": best_epoch,
        "best_val_acc": best_acc,
    }
