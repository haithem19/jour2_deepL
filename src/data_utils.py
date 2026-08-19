"""Chargement robuste de la transmission Klaxo-3.

Le fichier n'a pas d'en-tete et 196 lignes sur 88 875 portent un champ de
trop (une virgule non echappee quelque part dans la zone
city/state/country/shape/duration). Le debut (datetime) et la fin
(date_posted, latitude, longitude) de ces lignes restent fiables : on les
ancre depuis chaque extremite plutot que de compter sur une position fixe.
"""
import csv
import os

import pandas as pd

from download import ensure_data

COLUMNS = [
    "datetime", "city", "state", "country", "shape",
    "duration_seconds", "duration_hours_min", "comments",
    "date_posted", "latitude", "longitude",
]


def load_raw(path=None):
    """Lit chaque ligne de la transmission, sans en perdre une seule.

    Retourne un DataFrame de 88 875 lignes avec, en plus des 11 colonnes,
    une colonne booleenne `ligne_malformee` qui marque les lignes ou un
    champ surnumeraire a ete detecte et absorbe dans `comments`.
    """
    if path is None:
        path = ensure_data()

    records = []
    malformed_flags = []
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            n = len(row)
            if n == 11:
                records.append(row)
                malformed_flags.append(False)
            elif n > 11:
                # champs surnumeraires : on ancre datetime au debut et
                # date_posted/latitude/longitude a la fin, le surplus du
                # milieu part dans comments plutot que d'etre perdu.
                datetime_ = row[0]
                date_posted, latitude, longitude = row[-3], row[-2], row[-1]
                middle = row[1:-3]  # city, state, country, shape, duration_seconds, duration_hours_min, comments (+extra)
                city, state, country = middle[0], middle[1], middle[2]
                comments = " / ".join(x for x in middle[3:] if x)
                records.append([
                    datetime_, city, state, country, "", "", "",
                    comments, date_posted, latitude, longitude,
                ])
                malformed_flags.append(True)
            else:
                # ligne trop courte : on la garde quand meme, completee de vide
                row = row + [""] * (11 - n)
                records.append(row)
                malformed_flags.append(True)

    df = pd.DataFrame.from_records(records, columns=COLUMNS)
    df["ligne_malformee"] = malformed_flags
    return df


if __name__ == "__main__":
    df = load_raw()
    print(df.shape)
    print("lignes malformees:", df["ligne_malformee"].sum())
