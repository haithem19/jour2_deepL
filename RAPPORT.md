# RAPPORT — Le Bureau d'Analyse Terrestre (partie 2)

## Acte 1 : l'héritage

### Phase 0 — refaire les calculs du disparu

**Quelle date j'utilise, et pourquoi.** La transmission porte deux dates :
`datetime` (l'instant où le témoin lève les yeux) et `date_posted` (le
moment où le Bureau publie/traite le dossier, parfois des mois plus tard).
Le dossier du disparu parle d'un phénomène d'*observation* — quel jour les
gens regardent le ciel, quel jour de la semaine, quel mois — donc j'utilise
**`datetime`**. `date_posted` mesurerait le rythme de travail du Bureau, pas
celui du ciel.

**Décisions de nettoyage nécessaires pour retomber sur les chiffres :**
- `24:00` est une notation valide pour minuit le lendemain ; `strptime`
  la rejette (`%H` va de 00 à 23). Sans normalisation, 1 262 relevés perdent
  leur date pour une raison purement typographique. Je la convertis en
  `+1 jour, 00:00`.
- Le dossier annonce une fenêtre de **8 894 jours, de 1990 à 2014**. Le
  fichier contient aussi des dates clairement fautives (1906, 1910, 1914…,
  des coquilles de saisie visibles — quelques relevés isolés au milieu d'un
  vide de plusieurs décennies). Je retiens la même fenêtre que le dossier :
  `1990-01-01` → `2014-05-08` (dernière date présente dans le fichier), soit
  exactement 8 894 jours.

**Résultats (reproduits depuis le fichier, `src/phase0_heritage.py`) :**

| Chiffre du dossier | Ce qu'il mesure | Valeur recalculée |
|---|---|---|
| 8 894 jours, 1990–2014 | étendue de la fenêtre retenue | **8 894 jours** (1990-01-01 → 2014-05-08) |
| 9,2 relevés/jour | volume moyen quotidien sur la fenêtre | **9,18** |
| 51 le 4 juillet | moyenne de relevés un 4 juillet, sur les années complètes (2014 s'arrête en mai, elle ne peut pas contenir de 4 juillet et sort donc du dénominateur) | **50,8** (arrondi 51) — 1 220 relevés sur 24 années |
| 17,7 % samedi / 12,6 % lundi | part de chaque jour de semaine dans le total | **17,7 % / 12,6 %** |
| 11,3 % juillet / 6,2 % février | part de chaque mois dans le total | **11,3 % / 6,2 %** |
| croissance continue d'année en année | tendance du volume annuel | **partiellement fausse, voir plus bas** |

**Ajouts demandés :**
- Maximum de relevés en une seule journée sur toute la transmission :
  **206 relevés, le 4 juillet 2010**.
- Rang du 4 juillet dans ce classement : **rang 1** — le record absolu de la
  transmission est un 4 juillet. Sur les 10 journées les plus chargées,
  **5 sont des 4 juillet** (2010, 2012, 2013, 2011, 2009).

Top 10 des journées les plus chargées :

| Rang | Jour | Relevés |
|---|---|---|
| 1 | 2010-07-04 | 206 |
| 2 | 1999-11-16 | 195 |
| 3 | 2012-07-04 | 192 |
| 4 | 2013-07-04 | 180 |
| 5 | 2011-07-04 | 155 |
| 6 | 2009-09-19 | 129 |
| 7 | 2014-01-01 | 99 |
| 8 | 2013-12-31 | 96 |
| 9 | 2004-10-31 | 94 |
| 10 | 2009-07-04 | 88 |

Courbe du volume annuel : [figures/phase0_volume_annuel.png](figures/phase0_volume_annuel.png)

**Ce que chaque chiffre répond exactement, en une phrase :**
- 8 894 jours / 9,2 par jour → « combien le ciel terrestre produit-il de
  relevés en moyenne, sur quelle période ? »
- 51 le 4 juillet → « le 4 juillet est-il un jour statistiquement
  exceptionnel ? » (oui : ~5,5× la moyenne).
- 17,7 %/12,6 % et 11,3 %/6,2 % → « le rythme humain (week-end, saison
  d'été) influence-t-il le volume de signalements ? »
- croissance annuelle → « la population qui regarde le ciel et qui écrit au
  Bureau augmente-t-elle avec le temps ? »
- maximum journalier + rang du 4 juillet → « le 4 juillet n'est pas
  seulement au-dessus de la moyenne, c'est littéralement le record absolu de
  toute la transmission — et il l'est 5 fois sur les 25 années couvertes. »

**Une nuance que le dossier ne dit pas.** La croissance n'est *pas*
continue d'année en année : le volume **baisse** par rapport à l'année
précédente en 1991, 1996, 2000, 2005, 2006, 2009, 2010 et 2013 (2014 est
tronquée à mai, sa chute n'est pas une vraie baisse). La tendance de fond
sur 1990–2013 est bien une forte hausse (×26 entre 1990 et 2012), mais dire
qu'elle est *continue* est inexact au sens strict. Je le note ici parce que
c'est le genre de détail que le Conseil aime retrouver sans avoir à le
redemander — le reste du dossier (4 juillet, week-end, saisonnalité) se
reproduit lui à l'identique.
