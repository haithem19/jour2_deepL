"""Prepare le jeu 'comments -> shape' pour tout l'acte 2 et l'acte 3.

Trois decisions, documentees et appliquees ici pour que chaque phase reparte
de la meme base :

1. Les relevés sans forme (colonne `shape` vide) sont retires : on ne peut
   ni entrainer ni evaluer un classifieur de forme sur une cible absente.
2. Les deux classes fourre-tout `unknown` et `other` sont retirees : ce ne
   sont pas des formes, ce sont des aveux de ne pas savoir. Les garder
   ferait apprendre au modele a reconnaitre "un témoignage vague" plutot
   qu'une forme, et pollue le score par classe.
3. Les doublons de sens sont fusionnes : `round` -> `circle`,
   `changed` -> `changing` (memes mots, deux orthographes/formes verbales
   choisies par des témoins ou des employés différents).
"""
import os

import pandas as pd

from data_utils import load_raw

DROPPED_CLASSES = {"unknown", "other"}
MERGE_MAP = {"round": "circle", "changed": "changing"}


def clean_shape_dataset(df=None):
    if df is None:
        df = load_raw()
    d = df.copy()
    d["shape"] = d["shape"].str.strip().str.lower()

    n_total = len(d)
    n_no_shape = int((d["shape"] == "").sum() + d["shape"].isna().sum())

    d = d[(d["shape"] != "") & d["shape"].notna()]
    n_after_no_shape = len(d)

    n_fourretout = int(d["shape"].isin(DROPPED_CLASSES).sum())
    d = d[~d["shape"].isin(DROPPED_CLASSES)]
    n_after_fourretout = len(d)

    n_doublons = int(d["shape"].isin(MERGE_MAP.keys()).sum())
    d["shape"] = d["shape"].replace(MERGE_MAP)
    n_final = len(d)

    d = d[d["comments"].str.strip() != ""]
    n_after_empty_comments = len(d)

    stats = {
        "n_total": n_total,
        "n_no_shape": n_no_shape,
        "n_after_no_shape": n_after_no_shape,
        "n_fourretout": n_fourretout,
        "n_after_fourretout": n_after_fourretout,
        "n_doublons": n_doublons,
        "n_final": n_final,
        "n_after_empty_comments": n_after_empty_comments,
        "n_classes": d["shape"].nunique(),
    }
    return d.reset_index(drop=True), stats


def split_dataset(d, seed=0, train_frac=0.8, val_frac=0.1):
    """Découpe stratifiée fixe (une fois pour toutes les phases de l'acte 2/3)."""
    d = d.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    train_parts, val_parts, test_parts = [], [], []
    for _, grp in d.groupby("shape"):
        n = len(grp)
        n_train = int(n * train_frac)
        n_val = int(n * val_frac)
        train_parts.append(grp.iloc[:n_train])
        val_parts.append(grp.iloc[n_train:n_train + n_val])
        test_parts.append(grp.iloc[n_train + n_val:])
    train = pd.concat(train_parts).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    val = pd.concat(val_parts).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    test = pd.concat(test_parts).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return train, val, test


if __name__ == "__main__":
    d, stats = clean_shape_dataset()
    print(stats)
    print(d["shape"].value_counts().to_string())
    train, val, test = split_dataset(d)
    print("train/val/test:", len(train), len(val), len(test))
