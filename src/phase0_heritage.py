"""Phase 0 : refaire les calculs du disparu.

Reproduit les quatre affirmations du dossier a partir du fichier, sans les
recopier, puis ajoute le maximum journalier sur toute la transmission et le
rang du 4 juillet dans ce classement.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from data_utils import load_raw

FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def prepare(df):
    # Deux dates dans la transmission : datetime (l'observation, quand le
    # temoin leve les yeux) et date_posted (quand le Bureau publie/traite le
    # dossier, des semaines ou des mois plus tard). Le dossier du disparu
    # parle de "ce que le ciel terrestre produit" jour par jour -- samedi vs
    # lundi, 4 juillet, saisonnalite -- c'est un phenomene d'OBSERVATION, pas
    # de publication. On utilise donc `datetime`.
    d = df.copy()
    # "24:00" est une notation valide chez certains temoins/logiciels pour
    # minuit du jour suivant ; strptime la rejette (%H va de 00 a 23). On la
    # normalise en 00:00 le lendemain avant de parser, sinon 1262 relevés
    # perdent leur date pour une raison purement notationnelle.
    dt_fixed = d["datetime"].str.replace(" 24:00", " 00:00", regex=False)
    parsed = pd.to_datetime(dt_fixed, format="%m/%d/%Y %H:%M", errors="coerce")
    was_24h = d["datetime"].str.contains(" 24:00", na=False)
    parsed = parsed.where(~was_24h, parsed + pd.Timedelta(days=1))
    d["obs_date"] = parsed
    return d


def main():
    df = prepare(load_raw())

    # Quelques dizaines de relevés portent une annee visiblement fautive
    # (1906, 1910, ... clairement des coquilles de saisie -- 20xx tape 19xx,
    # ou pire). Le dossier du disparu couvre "8894 jours, de 1990 a 2014" :
    # on retient donc la meme fenetre, ce qui est aussi la periode ou la
    # sonde/le Bureau a vraiment ete actif.
    dated = df.dropna(subset=["obs_date"]).copy()
    valid = dated[(dated["obs_date"].dt.year >= 1990) & (dated["obs_date"].dt.year <= 2014)].copy()
    valid["day"] = valid["obs_date"].dt.date
    valid["year"] = valid["obs_date"].dt.year
    valid["weekday"] = valid["obs_date"].dt.day_name()
    valid["month"] = valid["obs_date"].dt.month

    # bornes de la transmission
    first_day = valid["obs_date"].min().normalize()
    last_day = valid["obs_date"].max().normalize()
    nb_jours = (last_day - first_day).days + 1
    moyenne_jour = len(valid) / nb_jours

    # 4 juillet : le dossier donne "51" comme les autres chiffres de ce
    # paragraphe (9,2/jour, 17,7% samedi...), donc une moyenne, pas un total.
    # On moyenne sur le nombre d'annees couvertes par la fenetre 1990-2014.
    # 2014 s'arrete le 8 mai : cette annee-la ne peut structurellement pas
    # contenir de 4 juillet, elle ne compte donc pas au denominateur.
    is_july4 = (valid["obs_date"].dt.month == 7) & (valid["obs_date"].dt.day == 4)
    nb_annees_completes = valid.loc[valid["year"] < 2014, "year"].nunique()
    nb_july4_total = int(is_july4.sum())
    nb_july4_moyenne = nb_july4_total / nb_annees_completes

    # jour de semaine
    part_samedi = (valid["weekday"] == "Saturday").mean() * 100
    part_lundi = (valid["weekday"] == "Monday").mean() * 100

    # mois
    part_juillet = (valid["month"] == 7).mean() * 100
    part_fevrier = (valid["month"] == 2).mean() * 100

    # volume annuel (annees completes seulement pour le verdict de croissance,
    # mais on rend la courbe brute, 2014 y compris meme si l'annee est
    # tronquee)
    volume_annuel = valid.groupby("year").size().sort_index()

    # classement des journees les plus chargees
    par_jour = valid.groupby("day").size().sort_values(ascending=False)
    top10 = par_jour.head(10)
    max_jour = int(par_jour.iloc[0])
    date_max = par_jour.index[0]

    # rang du 4 juillet (toutes annees confondues -> on prend l'annee ou le
    # 4 juillet a le plus de relevés, comme un "jour" au sens du classement)
    par_jour_reset = par_jour.reset_index()
    par_jour_reset.columns = ["day", "count"]
    par_jour_reset["rang"] = range(1, len(par_jour_reset) + 1)
    july4_days = par_jour_reset[
        (pd.to_datetime(par_jour_reset["day"]).dt.month == 7)
        & (pd.to_datetime(par_jour_reset["day"]).dt.day == 4)
    ]
    meilleur_4_juillet = july4_days.iloc[0]

    # figure : volume annuel
    plt.figure(figsize=(9, 4))
    volume_annuel.plot(kind="line", marker="o")
    plt.title("Volume annuel de relevés (date d'observation)")
    plt.xlabel("Année")
    plt.ylabel("Nombre de relevés")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "phase0_volume_annuel.png"), dpi=110)
    plt.close()

    print("=== Phase 0 ===")
    print(f"Bornes: {first_day.date()} -> {last_day.date()}  |  nb_jours={nb_jours}")
    print(f"Moyenne relevés/jour: {moyenne_jour:.2f}")
    print(f"Relevés le 4 juillet: {nb_july4_total} au total sur {nb_annees_completes} années complètes -> moyenne {nb_july4_moyenne:.1f}/an (arrondi {round(nb_july4_moyenne)})")
    print(f"Part samedi: {part_samedi:.1f}%  |  Part lundi: {part_lundi:.1f}%")
    print(f"Part juillet: {part_juillet:.1f}%  |  Part février: {part_fevrier:.1f}%")
    print(f"Maximum journalier sur toute la transmission: {max_jour} relevés le {date_max}")
    print(f"Meilleur 4 juillet: {int(meilleur_4_juillet['day'].day) if hasattr(meilleur_4_juillet['day'],'day') else meilleur_4_juillet['day']} -> {meilleur_4_juillet['count']} relevés, rang {meilleur_4_juillet['rang']} sur {len(par_jour_reset)} journées distinctes")
    print("\nTop 10 des journées les plus chargées:")
    print(top10.to_string())
    print("\nVolume annuel:")
    print(volume_annuel.to_string())

    return {
        "nb_jours": nb_jours,
        "moyenne_jour": moyenne_jour,
        "nb_july4_total": nb_july4_total,
        "nb_july4_moyenne": nb_july4_moyenne,
        "part_samedi": part_samedi,
        "part_lundi": part_lundi,
        "part_juillet": part_juillet,
        "part_fevrier": part_fevrier,
        "max_jour": max_jour,
        "date_max": date_max,
        "rang_4_juillet": int(meilleur_4_juillet["rang"]),
        "count_meilleur_4_juillet": int(meilleur_4_juillet["count"]),
        "top10": top10,
        "volume_annuel": volume_annuel,
    }


if __name__ == "__main__":
    main()
