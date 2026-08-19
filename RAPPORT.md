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

### Phase 1 — le chiffre était vrai, la flotte est perdue

**1. Ce que le chiffre du 4 juillet disait réellement.**

Le chiffre dit une seule chose, mesurée : *le 4 juillet, le Bureau reçoit en
moyenne 5,5 fois plus de signalements qu'un jour ordinaire*. Il ne dit rien
sur *pourquoi*. Le dossier choisit l'explication « la population regarde le
ciel ce jour-là, elle est habituée à y voir des choses, et elle n'y prêtera
pas attention » — mais c'est l'explication la moins compatible avec le
chiffre lui-même : un pic de *signalements* est un pic d'*attention*, pas
un creux. Si les gens signalaient moins ce qu'ils voient un 4 juillet, le
chiffre serait en dessous de la moyenne, pas 5,5× au-dessus.

Trois autres lectures, au moins aussi valables :

- **Les feux d'artifice.** 126 des 1 274 relevés du 4 juillet (près de
  10 %) mentionnent explicitement *firework(s)* dans le témoignage. Le
  4 juillet, des millions de Terriens regardent délibérément le ciel au
  même moment, au même endroit (la fête est locale, groupée), pour un
  spectacle lumineux inhabituel. Un pic de signalements ce soir-là ne prouve
  rien sur ce qui vole, seulement sur qui regarde et quand.
- **Un biais de disponibilité culturel.** Le 4 juillet est gravé dans le
  calendrier collectif comme *la* date où on lève les yeux. Un même
  phénomène ambigu (avion, planète, lanterne) qui passerait inaperçu ou
  serait laissé de côté un mardi de mars a, ce soir-là, un public tout
  trouvé et une raison sociale de le raconter (on en parle déjà entre
  convives).
- **Un effet d'entraînement du signalement, pas de l'observation.** Une
  fête nationale produit des rassemblements : quand une personne dans une
  foule dit « regarde, là-haut ! », plusieurs autres regardent et
  signalent le même objet indépendamment. Le chiffre de 206 relevés en une
  seule journée (2010-07-04, le record absolu de toute la transmission)
  ressemble beaucoup plus à *un* événement vu par des dizaines de témoins
  qu'à des dizaines d'événements distincts — exactement le phénomène que la
  phase 7 de la partie 1 (Tinley Park) avait déjà mis en évidence.

Le dossier a confondu « le 4 juillet est un jour où on nous signale
beaucoup de choses » avec « le 4 juillet est un bon jour pour ne pas être
vus ». Ce sont les deux affirmations opposées.

**2. Trois relevés recopiés tels quels, choisis pour montrer ce qu'un
comptage ne verra jamais.**

Un comptage voit une ligne, une date, une forme (`circle`, `light`...). Il
ne voit pas *pourquoi* la case forme a été remplie ainsi. Trois témoignages
du 4 juillet, forme déclarée entre parenthèses :

> « MANY PEOPLE ON DOCK WAITING FOR FIREWORKS DISPLAY SEE A RED CIRCLE
> HOVERING AND THEN MOVE SLOWLY WEST. » *(forme : circle)*

> « Every year on july 4th we attend a large party which when it gets
> dark&#44 fireworks are set off all evening.  The number of people there »
> *(forme : circle — témoignage tronqué à 135 caractères, la phrase
> s'arrête au milieu)*

> « UFOs amused by July 4th fireworks over Lincoln&#44 NE? » *(forme :
> light)*

Le comptage voit trois lignes « circle »/« light » du 4 juillet et les
ajoute au total de la journée. Il ne voit pas que les trois témoins
décrivent, dans leurs propres mots, un contexte de feu d'artifice — et que
le troisième pose même la question à la place du Bureau, avec un point
d'interrogation. Un comptage ne fait pas la différence entre un
signalement et un doute exprimé par le témoin lui-même.

**3. La commande passée au Conseil.**

*Tâche : à partir du texte libre d'un témoignage (`comments`), prédire la
forme de l'objet observé (`shape`) telle que la retiendrait un analyste qui
aurait lu le témoignage en entier.*

- **Entrée :** une chaîne de caractères, le témoignage brut tel qu'écrit
  par le témoin (jusqu'à 135 caractères, en anglais, souvent télégraphique).
- **Sortie :** une classe parmi les valeurs (nettoyées) de la colonne
  `shape`.

Un système qui *lit* peut trancher une question qu'aucun comptage ne
tranchera jamais : *ce témoignage particulier décrit-il un phénomène
compatible avec un feu d'artifice (couleurs, position basse, disparition
rapide, mention explicite de la fête) plutôt qu'un objet volant
anormal ?* Le comptage sait seulement qu'il y a eu un pic ce jour-là ; la
lecture peut dire *ce que les gens ont vu passer*, relevé par relevé, et
donc si le pic du 4 juillet est un pic de vrais objets non identifiés ou un
pic de feux d'artifice mal identifiés.

## Acte 2 : le détecteur de formes

**Architecture retenue et pourquoi.** Un empilement de convolutions 1D sur
les embeddings de mots (`src/model.py`), pas un réseau récurrent : chaque
position du texte est traitée indépendamment puis mélangée par les couches
suivantes, ce qui correspond exactement à la contrainte que la salle des
calculs posera en phase 6 (« toutes les positions traitées de front »).
La normalisation est paramétrable (`batch` ou `layer`) parce que la phase 7
demandera de changer précisément ce point.

**État du terrain, vérifié (`src/shape_dataset.py`).** Sur les 88 875
relevés : 2 922 n'ont pas de forme renseignée (trou du terrain vérifié) —
mon chargeur robuste de la phase 0/1 (partie « acte 1 ») en ajoute 196 de
plus, issus des lignes malformées (12 champs au lieu de 11, cf.
`data_utils.py`) pour lesquelles je ne recompose pas la colonne `shape` de
façon fiable : plutôt que de deviner, je la laisse vide. D'où 3 118 lignes
sans forme dans mon pipeline, exactement 2 922 + 196. Après retrait :
85 757 lignes. Le détail des trois décisions de nettoyage (fourre-tout,
doublons) est dans la phase 3 ci-dessous, puisque c'est elle qui les exige.

### Phase 2 — le test d'acceptation du Bureau

8 relevés (une classe différente chacun), modèle minuscule (embedding 32,
2 couches de convolution, LayerNorm, ~15k paramètres), Adam lr=5e-3.

- **Itérations nécessaires : 6.** Bon du premier coup — pas de liste de
  correctifs à tenir, la tâche est triviale à cette échelle (8 exemples,
  25 classes possibles, aucune contrainte de généralisation).
- **Courbe de perte :** [figures/phase2_courbe_perte.png](figures/phase2_courbe_perte.png)
- **Les 8 prédictions finales, toutes correctes** (voir sortie de
  `src/phase2_acceptance.py`) : circle, triangle, fireball, light, sphere,
  diamond, oval, cross — prédits = vrais, sans exception.

**Ce que ce test prouve, et ce qu'il ne prouve pas.** Il prouve que le
montage (embedding → convolutions → pooling → classifieur) est capable de
faire circuler un gradient jusqu'à zéro erreur sur des données qu'il voit
directement — aucun bug de câblage (mauvaise dimension, gradient coupé,
cible mal alignée). Il ne prouve strictement rien sur la capacité du modèle
à généraliser à un relevé jamais vu : avec 25 classes et seulement 8
exemples, mémoriser 8 embeddings de mots isolés suffit largement. C'est un
test de plomberie, pas un test de compétence.

### Phase 3 — battre le service statistique

**Les trois décisions de nettoyage, chacune appliquée dans
`clean_shape_dataset()` :**

1. **Les 3 118 relevés sans forme** (2 922 vrais trous + 196 lignes
   malformées) sortent du jeu : on ne peut ni entraîner ni évaluer un
   classifieur de forme sans cible.
2. **Les deux fourre-tout `unknown` (6 319) et `other` (6 247)** sortent
   aussi : ce ne sont pas des formes, ce sont des aveux d'ignorance du
   témoin. Les garder ferait apprendre au modèle à repérer « un témoignage
   vague », pas une forme, et pollue les scores par classe.
3. **Les doublons de sens sont fusionnés** : `round` (2 relevés) →
   `circle`, `changed` (1 relevé) → `changing`. Même forme, deux
   graphies/formes verbales.

Résultat : **25 classes**, **73 191 relevés** utilisables (73 183 après
retrait de quelques commentaires vides), très déséquilibrées — `light`
(17 870) contre `dome` ou `flare` (1 seul relevé chacun). Ce déséquilibre
est gardé tel quel : ce n'est pas à moi de décider qu'une forme rare
n'existe pas.

**Découpe et classes communes** (`shape_dataset.split_dataset`, stratifié,
graine fixe) : 25 classes, 58 534 relevés en apprentissage, 7 308 en
validation, 7 341 en test — identiques pour les trois systèmes.

**Trois systèmes, un seul test :**

| Système | Accuracy | Macro-F1 |
|---|---|---|
| Stagiaire (toujours la classe majoritaire, `light`) | 24,3 % | 0,016 |
| Service statistique (comptages de mots + régression logistique, `sklearn`, convergée) | 53,6 % | 0,358 |
| **Mon CNN (PyTorch)** | **55,3 %** | **0,378** |

Le CNN bat le linéaire, sur l'accuracy comme sur le macro-F1 (qui compte
chaque classe une fois, indépendamment de sa taille — la moins généreuse
des deux mesures ici vu le déséquilibre 17 870 contre 1).

**Ce qu'il a fallu pour y arriver** (deux tentatives, l'écart entre elles
mérite d'être gardé) :
- 1ère tentative : embedding 64, 3 couches, pooling par **moyenne** sur les
  positions, 5 puis 10 époques → plafonne à 52–53 % de validation, *sous*
  le linéaire. La moyenne dilue le signal : quand le mot qui compte est un
  seul mot au milieu d'un témoignage de 20 tokens, le noyer dans une
  moyenne l'affaiblit.
- 2ème tentative : pooling par **maximum**, longueur maximale réduite à 32
  jetons (couvre le 95ᵉ centile de la longueur réelle des témoignages),
  `dropout=0.3`, arrêt anticipé sur la perte de validation (patience 3) →
  meilleure époque 7/10, **55,3 %**. Le max-pooling laisse une seule
  activation forte suffire à faire pencher la décision, ce qui colle mieux
  à une tâche où un seul mot du témoignage (souvent le nom de la forme
  elle-même, cf. phase 8) porte l'essentiel du signal.

**À chaque essai, ses deux courbes :** [figures/phase3_cnn_courbes.png](figures/phase3_cnn_courbes.png)
(perte apprentissage vs validation, CNN retenu). Le linéaire n'a pas de
courbe par époque (`lbfgs`, pas de descente de gradient itérée à observer)
mais ses deux pertes finales sont dans le tableau ci-dessous pour rester
honnête sur le même format apprentissage/validation :

| | perte apprentissage | perte validation |
|---|---|---|
| Linéaire | 1,057 | 1,674 |
| CNN (meilleure époque) | 1,450 | 1,567 |

**Ce qui se passe entre le texte brut et le premier nombre :** le
témoignage passe par `tokenize()` (minuscules, entités HTML décodées,
mots/ponctuation séparés), chaque jeton devient un entier via le
vocabulaire appris sur l'apprentissage seul (`Vocab`, fréquence ≥ 2,
8000 mots max, `<unk>` sinon), la séquence est complétée à 32 positions
avec un jeton `<pad>` = 0. Le premier nombre qui entre réellement dans le
réseau est donc une liste de 32 entiers, avant même la couche
d'embedding.

### Phase 4 — le carnet de pannes

Montage de la phase 3 repris tel quel, cassé volontairement trois fois,
remis d'aplomb entre chaque (`src/phase4_carnet_pannes.py`, jeu réduit à
8000/2000 relevés pour itérer vite — seule la signature compte ici, pas le
score).

**Fiche 1 — excellent à l'entraînement, bête à l'évaluation, sans qu'une
donnée n'ait changé**
- *Geste exact :* ne jamais appeler `model.eval()` avant de noter le
  modèle, et évaluer par petits lots (batch=8). `BatchNorm` continue à
  utiliser les statistiques du lot courant au lieu des moyennes glissantes
  apprises, et `Dropout` continue à éteindre des neurones au hasard.
- *Signature (figure) :* [figures/phase4_panne1_train_eval.png](figures/phase4_panne1_train_eval.png) —
  huit évaluations du même modèle sur les mêmes données : en mode `eval()`,
  une ligne plate à 0,416 (déterministe, bit pour bit) ; en mode `train()`
  oublié, une accuracy plus basse (~0,38–0,39) *et qui varie* à chaque
  passage alors que rien n'a changé.
- *Test qui la distingue en moins d'une minute :* relancer l'évaluation
  deux fois de suite sur le même modèle, mêmes données. Si les deux
  résultats diffèrent, c'est cette panne — aucune des deux autres n'est
  capable de produire un résultat non reproductible à modèle figé.

**Fiche 2 — la perte descend proprement, les prédictions sont pires que le
hasard**
- *Geste exact :* décoder les prédictions à l'évaluation avec une table
  classe→index différente de celle utilisée à l'entraînement (ici, une
  rotation complète des 25 classes — aucune ne retombe sur elle-même).
  L'entraînement lui-même n'est pas touché : les gradients apprennent
  correctement à séparer les vraies classes.
- *Signature (figure) :* [figures/phase4_panne2_label_mismatch.png](figures/phase4_panne2_label_mismatch.png) —
  courbe de perte parfaitement normale, en baisse continue (2,71 → 1,89 sur
  5 époques). Mais accuracy = **3,05 %** avec le décodage buggé contre
  **45,2 %** avec le bon décodage, et le hasard pur (1/25 classes) donne
  4,0 % : le système est *systématiquement* moins bon que hasard, pas juste
  bruité, parce que la rotation ne laisse aucune classe s'aligner par
  accident.
- *Test qui la distingue en moins d'une minute :* regarder la courbe de
  perte. Si elle est saine (en baisse, sans palier) mais que l'accuracy est
  catastrophique, ce n'est pas un problème d'apprentissage — c'est un
  problème de lecture du résultat. Vérifier ensuite que
  `idx_to_class`/`label_to_idx` sont bien la même table des deux côtés du
  code.

**Fiche 3 — la perte se fige, quoi qu'on fasse tourner derrière**
- *Geste exact :* `loss.backward()` est appelé, mais `optimizer.step()`
  ne l'est jamais (bug très concret : une ligne commentée, ou un
  optimiseur reconstruit à chaque itération sur des paramètres qui ne sont
  plus ceux du modèle). Les poids ne bougent littéralement jamais.
- *Signature (figure) :* [figures/phase4_panne3_frozen.png](figures/phase4_panne3_frozen.png) —
  perte quasi identique à chaque époque (4,522 / 4,530 / 4,536 / 4,526 /
  4,523 — la variation résiduelle vient uniquement du tirage aléatoire des
  lots, pas de l'apprentissage), alors que la perte de la phase 3 baissait
  franchement (2,15 → 1,45 en quelques époques sur un jeu comparable).
- *Test qui la distingue en moins d'une minute :* imprimer la norme des
  gradients (`sum(p.grad.abs().sum() for p in model.parameters())`) juste
  après `backward()`, puis comparer les poids avant/après `step()`. Non
  nuls mais poids inchangés → l'optimiseur ne s'applique pas. C'est la
  seule des trois pannes où le gradient existe mais ne sert à rien.

**Ce que ce carnet prouve :** trois courbes qui se ressemblent
superficiellement (« ça ne marche pas ») ont trois causes et trois remèdes
disjoints. Sans ce carnet, la tentation est de tout réessayer au hasard
(changer le taux d'apprentissage, ajouter des données) sur un bug qui n'a
rien à voir avec ces réglages — la fiche 2 en particulier resterait
invisible tant qu'on ne regarde que la courbe de perte, qui est parfaite.

### Phase 5 — le budget de calcul

Cible : ré-atteindre le score de la phase 3 (val_acc ≥ 0,5465), même
découpe, mêmes classes, en moins de temps machine. Quatre réglages testés
**un par un**, à partir de la config de la phase 3, sur la même machine
(`src/phase5_budget.py`) :

| Réglage (isolé) | Gain mesuré | Coût mesuré |
|---|---|---|
| `batch_size` 512 → 1024 | aucun — même temps par époque, moins de mises à jour | val_acc plafonne à 0,538 en 6 époques, cible jamais atteinte dans le budget testé |
| `max_len` 32 → 20 jetons | epochs 1,8× plus rapides (64,8 s vs 117,4 s pour 6 époques) | val_acc plafonne à 0,533, cible jamais atteinte |
| `channels`/`emb` 100 → 48 | epochs 3,3× plus rapides (35,8 s vs 117,4 s) | val_acc plafonne à 0,532, cible jamais atteinte |
| `lr` 2e-3 → 4e-3 (seul changement) | cible atteinte dès l'époque 5 (90–101 s) au lieu de l'époque 7 (142,5 s) | **aucun** — score final identique ou meilleur (0,548 vs 0,547) |

**Le piège que j'ai délibérément posé et dans lequel je suis tombé.**
Empiler les trois premiers réglages (batch 1024 + max_len 20 + canaux 48)
donne des époques 26× plus rapides (4,7 s vs 117,4 s) — et un modèle qui ne
dépasse jamais 0,525 même après 6 époques. Rapide à chaque pas, mais il ne
mène jamais à destination : c'est exactement la démonstration demandée par
le Conseil, « pourquoi aller trop vite finit par coûter plus cher que
d'aller lentement ». Réduire la capacité et le contexte en même temps que
la taille de lot cumule leurs coûts (moins de mises à jour, moins
d'information par exemple, moins de paramètres) sans qu'aucun de ces
réglages n'ait individuellement gagné de temps réel jusqu'à la cible.

**Montage retenu : un seul changement, `lr=4e-3`.** Poussé jusqu'à
convergence (10 époques) pour une comparaison loyale :

- Ancien montage (phase 3, `lr=2e-3`) : cible atteinte à l'**époque 7,
  142,5 s**.
- Nouveau montage (`lr=4e-3`, rien d'autre) : cible atteinte à l'**époque
  5, 101,5 s**.
- **Facteur d'accélération : 1,40×**, sans perte de score (0,5484 obtenu
  contre 0,5465 visé — légèrement mieux, pas moins bien).

Courbe temps écoulé → score, ancien et nouveau montage superposés :
[figures/phase5_temps_vs_score.png](figures/phase5_temps_vs_score.png)

Le gain est modeste comparé aux réglages qui semblaient plus spectaculaires
(3,3× par époque pour le modèle étroit) — et c'est justement le point : les
réglages spectaculaires n'atteignaient jamais la cible, seul celui qui
change une seule chose et qui a été mesuré isolément a livré un vrai gain
*net*, vérifié au chronomètre, sans compromis sur le score.

### Phase 6 — le champ de vision du modèle

**Longueur acceptée en entrée : 32 jetons** (troncature fixée dès la phase
3) — **longueur médiane réelle : 15 jetons** (95ᵉ centile 31, max observé
69). Le pipeline coupe donc une petite partie de la queue de distribution,
mais 32 jetons restent la référence à couvrir.

**Le montage de la phase 3 ne voit pas tout le témoignage — démontré avant
tout entraînement, par le calcul.** Trois couches de convolution, noyau 3,
sans dilatation :

| couche | dilation | ajout au champ de vision | champ de vision cumulé |
|---|---|---|---|
| 1 | 1 | +2 | 3 |
| 2 | 1 | +2 | 5 |
| 3 | 1 | +2 | **7** |

**7 jetons de champ de vision contre 32 acceptés en entrée : ça ne couvre
pas.** Un mot en position 27 ne peut mathématiquement pas être influencé
par le mot en position 0.

**Nouvel empilement : 5 couches dilatées (1, 2, 4, 8, 16), noyau 3 :**

| couche | dilation | ajout au champ de vision | champ de vision cumulé |
|---|---|---|---|
| 1 | 1 | +2 | 3 |
| 2 | 2 | +4 | 7 |
| 3 | 4 | +8 | 15 |
| 4 | 8 | +16 | 31 |
| 5 | 16 | +32 | **63** |

**63 > 32 : couvre désormais tout témoignage accepté en entrée.**

**Vérification expérimentale, décisive.** Un piège méthodologique à noter :
regarder la sortie *après le pooling global* ne prouve rien, parce que le
pooling agrège déjà toutes les positions — même le modèle à champ de
vision 7 « voit » tout le texte une fois qu'on moyenne/maximise sur
l'ensemble des positions. Le bon test regarde la feature *à une position
précise, avant le pooling* (`ShapeCNN.forward_features`). Sur un vrai
relevé de 28 jetons, en modifiant le premier mot et en lisant la feature à
la dernière position (27, la plus éloignée) :

- Montage peu profond (champ de vision 7 < distance 27) : la feature
  change de **0,00000000** — exactement zéro, pas juste petit. Position 27
  est mathématiquement indépendante de la position 0.
- Nouvel empilement (champ de vision 63 > distance 27) : la feature change
  de **0,03648**.

C'est la preuve, chiffrée, que le montage de la phase 3 ignore
structurellement le début d'un témoignage un peu long — quel que soit
l'entraînement, aucune quantité de données ne corrigera ça, c'est une
limite de l'architecture.

**Entraînement complet, comparaison au score défendu depuis la phase 3
(0,5531 test) :**

| Montage | Test accuracy |
|---|---|
| Phase 3 (champ de vision 7) | 0,5531 |
| Empilement profond, **sans** résidus | 0,5460 (↓) |
| Empilement profond, **avec** résidus | **0,5546** (↑) |

Empiler 5 couches dégrade le score sans précaution (0,5460 < 0,5531) :
c'est le problème connu du gradient qui s'atténue en traversant des
couches empilées (« vanishing gradient » / dégradation des réseaux
profonds). La solution retenue, déjà câblée dans `ShapeCNN` (`residual=True`) :
une connexion résiduelle par bloc, qui laisse le gradient — et
l'information — traverser directement la couche en plus de passer par la
convolution. Avec résidus, le champ de vision élargi ne coûte plus rien et
**gagne** même 0,15 point par rapport à la phase 3. Courbes :
[figures/phase6_profond_residus.png](figures/phase6_profond_residus.png)

### Phase 7 — quatre relevés à la fois

Montage de la phase 6 (profond + résidus) relancé avec `batch_size=4`, sans
rien changer d'autre. Attendu : `BatchNorm` calcule ses statistiques sur le
lot courant, donc un lot de 4 devrait les rendre très bruitées.

**Ce qui se passe réellement — et ce n'est pas ce que j'attendais.**

| Montage | Test accuracy |
|---|---|
| Phase 6 (BatchNorm, lot=512) | 0,5546 |
| BatchNorm, **lot=4** | 0,5186 |
| LayerNorm, **lot=4** | 0,5151 |
| LayerNorm, lot=512 | **0,5585** |

Le lot de 4 coûte bien ~3,6 points — mais **BatchNorm et LayerNorm perdent
quasiment la même chose** (0,5186 contre 0,5151). Si le problème était
purement « les statistiques de BatchNorm deviennent mauvaises avec 4
exemples », LayerNorm (qui ne regarde jamais les autres exemples du lot)
aurait dû rester bien au-dessus. Ce n'est pas le cas : l'essentiel de la
perte à lot=4 est un effet générique de tout petit lot (gradient bruité,
moins de régularisation implicite par le bruit du lot), pas une pathologie
propre à `BatchNorm`.

**Pourquoi BatchNorm résiste mieux qu'attendu ici.** `BatchNorm1d` sur un
tenseur `(lot, canaux, positions)` calcule ses statistiques sur *lot ×
positions* pour chaque canal, pas sur le lot seul. Avec un lot de 4 et
32 positions, chaque canal voit encore 128 valeurs pour estimer sa moyenne
et sa variance — pas 4. C'est ce qui sauve la mise ici, alors que le même
`BatchNorm` appliqué *après* un pooling global (sur un tenseur `(lot,
canaux)`, sans dimension position) serait beaucoup plus fragile à petit
lot : il ne resterait alors plus que le lot pour faire la moyenne.

**Ce qui, dans l'ancien montage, dépendait des autres relevés du lot et
n'aurait jamais dû en dépendre.** Même avec cet effet cushion, le principe
reste vrai : la sortie de `BatchNorm` pour *un* relevé dépend, ne serait-ce
qu'un peu, de quels *autres* relevés partagent son lot — deux passages du
même relevé dans deux lots différents ne donnent pas exactement la même
normalisation en mode entraînement. `LayerNorm` n'a structurellement pas ce
défaut : sa sortie pour un relevé ne dépend que de ce relevé.

**Le montage corrigé (LayerNorm), relancé à la taille de lot de la phase
6** (`batch_size=512`, jusqu'à convergence) : **0,5585**, légèrement
*mieux* que la référence BatchNorm de la phase 6 (0,5546). La correction ne
coûte donc rien quand la machine va bien — elle n'est pas un compromis,
juste un choix plus robuste.

Courbes avant/après à lot=4 : [figures/phase7_avant_apres.png](figures/phase7_avant_apres.png)

**Et sur un seul relevé (lot=1) ?** Testé directement : l'ancien montage
(BatchNorm) **tourne sans erreur** même à `batch_size=1`, en entraînement
— contrairement à l'intuition classique (« BatchNorm plante avec 1 exemple
»). La raison est la même que ci-dessus : la dimension *positions* (32)
fournit toujours assez de valeurs par canal pour calculer une variance,
même avec un seul relevé dans le lot. En revanche, deux vraies fragilités
subsistent avec l'ancien montage, et elles concernent la *prédiction* en
production plutôt que l'entraînement : (1) si quelqu'un oublie
`model.eval()` (panne 1, phase 4) au moment de prédire sur ce relevé
unique, `BatchNorm` utilisera les statistiques de ce relevé seul au lieu
des moyennes apprises — une source d'incohérence que `LayerNorm` ne peut
pas produire, par construction ; (2) si un futur remaniement du modèle
déplaçait la normalisation *après* le pooling global (sur un vecteur par
relevé, sans dimension position), `BatchNorm` y deviendrait bien la
panne classique et bloquante à lot=1. La correction retenue élimine les
deux risques par construction, même si le second ne s'est pas encore
matérialisé dans cette architecture précise.

### Phase 8 — le Conseil a lu trois relevés

**Liste des mots interdits** (`src/forbidden_words.py`) : **77 termes** —
les 25 classes retenues, plus `round` et `changed` (fusionnés en phase 3,
mêmes mots que `circle`/`changing`), plus pluriels, adjectifs
(`triangular`, `spherical`, `cylindrical`…) et graphies à trait d'union
(`cigar-shaped`, `egg-shaped`…). Masquage par expression régulière, sur
mots entiers, insensible à la casse, appliqué au texte brut **avant**
tokenisation — donc à l'apprentissage comme à l'évaluation.

**Preuve d'effectivité, calculée par le code :** relevés contenant encore
un mot interdit après masquage, sur les trois parties (train+val+test)
réunies — **0**. Vérifié par `count_forbidden()`, qui ré-applique le même
masquage puis recherche à nouveau les 77 termes.

**Réentraînement à l'identique** (même architecture que la phase 7 —
profond, résidus, LayerNorm — mêmes hyperparamètres, seule la colonne
`comments` change) :

| | accuracy | macro-F1 |
|---|---|---|
| Avant (vocabulaire des formes autorisé) | 0,5585 | 0,3764 |
| Après (vocabulaire des formes interdit) | 0,3591 | 0,1114 |
| **Chute** | **0,1994 (−35,7 %)** | **0,2650 (−70,4 %)** |

**Le macro-F1 chute presque deux fois plus, en relatif, que l'accuracy —
et ce n'est pas un hasard.** Le détail par classe (tri par chute
décroissante) : [figures/phase8_f1_par_classe.png](figures/phase8_f1_par_classe.png),
score global : [figures/phase8_deux_resumes.png](figures/phase8_deux_resumes.png)

| Classe | n (test) | F1 avant | F1 après | Chute |
|---|---|---|---|---|
| rectangle | 143 | 0,587 | 0,000 | 0,587 |
| diamond | 132 | 0,584 | 0,000 | 0,584 |
| egg | 85 | 0,509 | 0,000 | 0,509 |
| cylinder | 139 | 0,533 | 0,028 | 0,505 |
| teardrop | 83 | 0,446 | 0,000 | 0,446 |
| cigar | 225 | 0,564 | 0,125 | 0,440 |
| … | | | | |
| triangle | 850 | 0,699 | 0,429 | 0,270 |
| circle | 846 | 0,394 | 0,133 | 0,261 |
| disk | 601 | 0,515 | 0,368 | 0,146 |
| **light** | **1787** | **0,609** | **0,521** | **0,088** |

**Pourquoi les deux résumés racontent deux histoires différentes.**
`rectangle`, `diamond`, `egg`, `teardrop`, `cone`, `cross` s'effondrent
purement et simplement à **F1 = 0** dès que le mot est retiré : le modèle
n'a jamais appris d'autre indice pour ces formes, il recopiait le mot.
`light`, la classe la plus grosse (1 787 relevés de test, 24 % du jeu), ne
perd que 0,088 de F1 — parce que « light » est un mot tellement fréquent
dans l'anglais courant (« bright light », « strange light », « moving
light ») qu'une bonne partie du signal utile passait déjà par le
*contexte* autour du mot, pas seulement par le mot interdit lui-même,
contexte qui reste disponible après masquage. **L'accuracy est pondérée
par la taille des classes : elle est donc amortie par la résistance de
`light` (24 % du test) et des autres grosses classes** (`triangle`,
`circle`, `sphere`, `fireball`, `disk` — à elles cinq plus de la moitié du
test). **Le macro-F1 compte chaque classe une fois, petites et grosses
pareil : il expose sans filtre que la majorité des classes, prises
individuellement, ne savaient rien faire d'autre que recopier le mot de la
forme.** Le score global (accuracy) racontait donc une histoire
optimiste — « le modèle comprend des descriptions » — que le score par
classe dément : sur 19 des 25 classes, le modèle perd plus de la moitié de
son F1, et 6 s'effondrent à zéro. C'est très exactement ce que le Conseil
soupçonnait à la séance publique.

### Phase 9 — rendre des comptes sur trois décisions

Méthode : le mécanisme d'attention n'existe pas encore (il arrive à
l'acte 3) — l'attribution mot par mot se fait donc par **saillance de
gradient** : le gradient du score de la classe prédite par rapport à
l'embedding de chaque jeton, normalisé entre 0 et 1
(`src/phase9_comptes.py`, `saliency()`). Trois relevés du test, tirés du
modèle de la phase 8 (vocabulaire des formes toujours interdit) :

**1. Réussi** — [figures/phase9_réussi.png](figures/phase9_réussi.png) —
« *Large fiery meteor-like entry* » — vrai : `fireball`, prédit : `fireball`
(marge 0,96 sur `flash`, le 2ᵉ choix).
Mots les plus chauds : `meteor` (1,00), `fiery` (0,82), `large` (0,42).
- *Ce que la machine a retenu :* `meteor` et `fiery` — exactement les deux
  mots qu'un humain choisirait pour justifier « boule de feu ».
- *Ce qu'elle a ignoré :* `entry` (0,19, quasi nul), qui décrit pourtant le
  mouvement (une entrée dans l'atmosphère) — un humain y verrait une
  confirmation, la machine ne s'en sert pas.
- *Ce que ça apprend :* rien à charge ici — c'est le cas où le mot du
  témoignage et la forme réelle s'alignent naturellement ; la réussite ne
  prouve pas une compréhension plus large que celle vue en phase 8.

**2. Raté** — [figures/phase9_raté.png](figures/phase9_raté.png) — «*I
saw a strange saucer moving (not at all quickly either) away from the
sea, from a balcony.*» — vrai : `circle`, prédit : `disk` (marge 0,89 sur
`oval`, le 2ᵉ choix).
Mot le plus chaud, de loin : `saucer` (1,00) ; `strange` (0,70) loin
derrière ; tout le reste sous 0,45.
- *Ce que la machine a retenu :* `saucer` — à raison, c'est le seul mot
  vraiment descriptif de la phrase.
- *Ce qu'elle a ignoré :* rien d'important ne manque — la phrase ne
  contient tout simplement pas d'autre indice de forme qu'un humain aurait
  pu exploiter non plus.
- *Ce que le raté apprend sur le jeu de données, pas sur le modèle :*
  « saucer » (soucoupe) est, dans le monde réel, à mi-chemin entre `disk`
  et `circle` — deux classes que la phase 3 a délibérément *distinguées*
  l'une de l'autre (contrairement à `round`/`circle`, jamais fusionnées).
  Le modèle n'a pas mal lu le témoignage ; il a buté sur une frontière de
  classes que le témoin lui-même n'aurait probablement pas su tracer.

**3. Hésitation maximale** — [figures/phase9_hésitation.png](figures/phase9_hésitation.png) —
« *Small black object moving through woods.* » — vrai : `teardrop`,
1ᵉʳ choix : `triangle`, 2ᵉ choix : `sphere`, **marge 0,000** (les deux
premiers choix sont ex æquo) — et aucun des deux n'est la vraie classe.
Mots les plus chauds : `black` (1,00), `small` (0,62), `object` (0,61).
- *Ce que la machine a retenu :* les seuls mots qui existent dans la
  phrase — une couleur, une taille, un mot générique. Rien de spécifique à
  une forme.
- *Ce qu'un humain aurait vu, que la machine ne peut pas voir :* strictement
  rien de plus — un humain lisant ce même témoignage isolé ne devinerait
  pas non plus « teardrop » (goutte d'eau). Il n'y a pas d'indice manqué,
  il n'y a pas d'indice du tout.
- *Ce que ça apprend sur le jeu de données :* l'étiquette `teardrop` de ce
  relevé vient d'ailleurs que du texte — probablement de la case `shape`
  remplie séparément par le témoin sur le formulaire d'origine, sans lien
  avec la phrase qu'il a écrite dans `comments`. Ce n'est pas un raté du
  modèle, c'est une limite du témoignage lui-même : le texte et
  l'étiquette ne portent pas systématiquement la même information, et
  aucun modèle, aussi bon soit-il, ne peut deviner une case que le texte
  ne renseigne pas.

**Ce que ces trois pages disent au Conseil, en une phrase chacune :** le
modèle réussit quand le mot juste est présent (cas 1) ; il échoue
« intelligemment », sur une frontière de classes ambiguë plutôt qu'au
hasard (cas 2) ; et il hésite précisément quand le texte ne contient
objectivement aucune information de forme, ce qui est un problème du
dossier NUFORC, pas du réseau (cas 3).

## Acte 3 : le Bureau apprend à relire

### Phase 10 — chaque mot interroge les autres

Mécanisme codé entièrement à la main (`src/attention_maison.py`,
`UneTete`) : embeddings, trois couches linéaires sans biais (question,
étiquette, contenu), `Q @ Kᵀ / √d`, `softmax`, `poids @ V`. Rien
d'importé qui porte déjà le mécanisme dans son nom.

**Relevé choisi** (un vrai témoignage, contenant une reprise) : *« Object
silently traveled north -northwest. It was V shaped with five orange
lights on the perimeter and one white ligh in the center of »* — 26 jetons,
`it` en position 7 reprend `object` en position 0.

**Vérifications :**
- Chaque ligne de la matrice de poids somme à 1 (min et max mesurés :
  1,000000).
- La sortie a exactement la forme de l'entrée : `(1, 26, 16)` des deux
  côtés.
- La case `it → object` est localisée sans ambiguïté : poids = 0,0346.
  Le modèle n'est pas entraîné (embeddings et projections initialisés au
  hasard), donc cette valeur ne veut rien dire en soi — mais je sais
  exactement où elle est dans la matrice, ce qui est ce qu'on demande ici.

Matrice complète, mots en étiquettes de lignes et de colonnes :
[figures/phase10_matrice_attention.png](figures/phase10_matrice_attention.png)

### Phase 11 — le Conseil mélange vos mots

**Preuve que le conseiller a raison.** Même relevé, permutation aléatoire
des 26 mots, même mécanisme (`src/phase11_ordre.py`). Pour comparer
loyalement, la sortie mélangée est *réalignée* (chaque mot remis à sa
position d'origine) avant de la comparer mot à mot à la sortie de la
phrase correcte :

- **Écart maximal, avant correction : 0,00000021** — zéro aux erreurs
  d'arrondi flottant près. Chaque mot ressort de l'attention avec
  exactement la même valeur, qu'il soit lu dans l'ordre ou dans une
  bouillie. La preuve est numérique, pas une impression : le mécanisme du
  tableau traite une phrase comme un sac de mots, très exactement comme
  annoncé au tableau.

**Correction : un encodage de position, ajouté aux vecteurs d'entrée,
avant le mécanisme.** Une deuxième table d'embeddings (`pos_embedding`,
une position → un vecteur), additionnée à l'embedding du mot. Le
mécanisme à une tête (`UneTete`) n'est pas touché — c'est la même classe,
le même calcul, seule l'entrée change.

- **Écart maximal, après correction : 1,58** — largement au-dessus de
  zéro. Le mot `object` (position 0 dans la phrase correcte, position 1
  dans la version mélangée) ressort maintenant différent selon sa place :
  le même mot, à deux endroits différents, porte deux vecteurs différents,
  donc pose une question différente et reçoit une réponse différente du
  reste de la phrase.

**Où l'information manquante a été injectée, et pourquoi là.** Elle est
injectée dans les **vecteurs d'entrée**, avant tout calcul de question/
étiquette/contenu — pas dans les poids d'attention, pas après coup. C'est
le seul endroit qui marche : le mécanisme lui-même (produits matriciels,
softmax) est intrinsèquement aveugle à l'ordre des lignes qu'on lui donne,
donc la seule façon de lui donner une notion de position est de la coder
*dans le contenu de chaque ligne*, avant qu'il ne les compare entre elles.
L'injecter après (sur la sortie) ne changerait rien à *comment* les mots
se sont mélangés, seulement au résultat final — la question elle-même
resterait posée à l'aveugle.

Matrices de poids, avant/après, côte à côte :
[figures/phase11_matrice_avant.png](figures/phase11_matrice_avant.png) ·
[figures/phase11_matrice_apres.png](figures/phase11_matrice_apres.png)

### Phase 12 — le Conseil demande la facture

Mécanisme de la phase 11 (`UneTete`), inchangé, chronométré sur des
séquences synthétiques de 32 à 512 jetons (aucun vrai témoignage n'atteint
512 mots — c'est un test de passage à l'échelle du mécanisme, pas des
données). 30 passages par longueur, valeur retenue = **médiane** (pas un
tir unique), sur CPU, machine sans accélérateur.

| L (jetons) | temps médian | cases de la matrice de poids |
|---|---|---|
| 32 | 0,297 ms | 1 024 |
| 64 | 0,418 ms | 4 096 |
| 128 | 0,469 ms | 16 384 |
| 256 | 0,670 ms | 65 536 |
| 512 | 0,780 ms | 262 144 |

Courbe : [figures/phase12_facture.png](figures/phase12_facture.png)

**À chaque doublement de longueur, le nombre de cases de la matrice est
multiplié par exactement 4** (mesuré : 4,00× à chaque étape, sans
exception — c'est la signature du coût en L² du mécanisme : chaque mot
compare sa question à l'étiquette de *tous* les autres). **Le temps
mesuré, lui, n'est multiplié que par 1,1× à 1,4×** — très loin du facteur
4 attendu pour un coût dominé par le calcul. Ce n'est pas une contradiction
avec le coût quadratique : à ces longueurs (32 à 512 jetons, une seule
tête, un seul témoignage à la fois), le calcul réel (quelques centaines de
milliers de multiplications) est si petit qu'il est **dominé par le coût
fixe de chaque appel** (allocation de tenseurs, lancement des noyaux
PyTorch) — ce coût fixe ne change pas avec L, donc doubler L ne double
presque rien tant que le calcul lui-même reste minuscule devant ce plancher
incompressible.

**À quelle longueur la machine devient-elle inutilisable, d'après mes
chiffres et pas mon intuition : dans la plage testée (jusqu'à 512
jetons), jamais** — le passage le plus long mesuré prend 0,78 ms, et le
plus long témoignage réel de toute la transmission fait 69 jetons (7,4×
moins que 512). Mes mesures ne montrent aucun signe de rupture dans cette
plage ; dire à quel L précis le coût en L² finirait par dominer et
devenir gênant serait extrapoler au-delà de ce que j'ai mesuré, donc de
l'intuition, pas un chiffre. Ce que je peux dire à partir des chiffres :
c'est la **mémoire**, pas le temps, qui cédera la première si on pousse
très loin — la matrice de poids à elle seule occupe déjà 262 144 cases à
L=512 ; à L=100 000 (un texte long), elle en occuperait 10 milliards, soit
plusieurs dizaines de gigaoctets pour une seule tête d'un seul relevé.
Pour la tâche du Bureau (témoignages de quelques dizaines de mots), le
mécanisme n'est en pratique jamais le goulot d'étranglement.

### Phase 13 — deux regards sur le même relevé

Deux `UneTete` indépendantes (`src/phase13_deux_tetes.py`, `DeuxTetes`),
chacune avec ses propres `Wq`/`Wk`/`Wv`, recollées par une couche
linéaire. Même relevé qu'aux phases 10-12 (« Object silently traveled…
It was V shaped… »).

**Mesure de désaccord :** distance en variation totale moyenne entre les
lignes des deux matrices de poids (chaque ligne est une distribution de
probabilité qui somme à 1 ; la TV distance — la moitié de la distance L1 —
est la mesure standard entre deux distributions, bornée entre 0 identiques
et 1 disjointes ; justifie le choix en une ligne comme demandé).

- **Têtes A et B (initialisées indépendamment) : désaccord = 0,1661.**
- **Cas de contrôle, deux têtes parties avec les mêmes poids (`tete_b`
  copiée sur `tete_a`) : désaccord = 0,00e+00**, indiscernable du bruit
  flottant.

Sans ce point de contrôle, 0,166 ne veut rien dire en soi — trop haut ?
trop bas ? Comparé au contrôle (qui doit être et qui est bien nul), 0,166
est un vrai désaccord, pas un artefact numérique : les deux têtes
regardent, en partie, des choses différentes du même relevé.

Matrices côte à côte : [figures/phase13_tete_a.png](figures/phase13_tete_a.png) ·
[figures/phase13_tete_b.png](figures/phase13_tete_b.png)

**Limite honnête.** Aucune des deux têtes n'est entraînée : leur désaccord
vient uniquement de leur initialisation aléatoire différente, pas d'une
spécialisation apprise sur une vraie relation grammaticale (qui gouverne
quoi, quelle couleur va avec quel objet). Une fois entraînées sur la tâche
de l'acte 2, on pourrait en dire davantage : par exemple si le désaccord se
*concentre* sur des paires de mots grammaticalement liées (un pronom et
son antécédent, un adjectif et le nom qu'il qualifie) plutôt que d'être
diffus sur toute la phrase — ce qui indiquerait une vraie répartition du
travail entre les têtes, et pas seulement un vecteur aléatoire différent au
départ.

## Acte 4 : emprunter un cerveau terrien

### Phase 14 — le cerveau emprunté, et sa facture

**Modèle choisi :** `distilbert-base-uncased` (Hugging Face, libre,
66,4M paramètres, 6 couches) — le plus « petit » modèle de langue terrien
d'usage courant qui tourne sans encombre sur cette machine sans carte
graphique.

**Point de départ commun :** mêmes 25 classes, même découpe, même
interdiction du vocabulaire des formes que la phase 8. Ligne de
référence : **0,3591** (accuracy, notre CNN maison, phase 8).
Contrainte assumée et documentée : le fine-tuning tourne sur un
**sous-échantillon de 4 000 relevés d'apprentissage** (sur 58 534
disponibles) — DistilBERT sur CPU coûte environ 50 à 100 fois plus cher par
exemple que notre CNN maison, et le budget de cette machine ne permet pas
de fine-tuner sur l'intégralité en un temps raisonnable. **Le test, lui,
reste entier** (7 341 relevés) pour que le score reste comparable à celui
de la phase 8.

**Trois régimes, mesurés sur la même machine :**

| Régime | Params entraînés | % du total | Test accuracy | Temps entraînement | ms/pas | Δ mémoire RSS | Poids à sauvegarder |
|---|---|---|---|---|---|---|---|
| Gelé (sonde linéaire) | 19 225 | 0,03 % | 0,2855 | 270,7 s | 312,7 ms | −253 Mo | **0,08 Mo** |
| Partiel (2 dernières couches dégelées) | 14 194 969 | 21,4 % | 0,3145 | 277,1 s | 508,3 ms | +335 Mo | 54,16 Mo |
| LoRA (rang 8 sur q/v, les 6 couches) | 166 681 | 0,25 % | **0,3178** | 460,0 s | 566,4 ms | +142 Mo | **0,64 Mo** |
| *Référence (phase 8, CNN maison)* | *— (entraîné sur 58 534 relevés)* | *—* | *0,3591* | *— (~180 s)* | *—* | *—* | *~1,6 Mo* |

*(Δ mémoire négatif pour le régime gelé : mesure bruitée par le ramasse-miettes Python entre le chargement du modèle précédent et celui-ci — indicatif, pas un vrai gain.)*

**Ce que ça donne.** Aucun des trois régimes ne bat notre CNN maison sur
cette tâche, dans ces conditions. Ce n'est pas la conclusion « les gros
modèles gagnent toujours » qu'on attend d'un cerveau emprunté — et c'est
justement l'information utile : avec seulement 4 000 exemples
d'entraînement, un modèle pré-entraîné sur de l'anglais générique n'a pas
eu assez de données *spécifiques à la tâche* pour rattraper un CNN plus
petit mais entraîné sur 14× plus d'exemples et directement optimisé pour
cette classification. **Réglage crédité malgré tout :** parmi les trois,
LoRA gagne — meilleur score (0,3178), et surtout un poids à sauvegarder
quasi identique au régime gelé (0,64 Mo contre 54,16 Mo pour le partiel)
pour un score proche du partiel. Sur 6 couches touchées au lieu de 2, il
récupère plus de capacité utile que le partiel pour une fraction de son
coût de stockage.

**Ce que le Bureau peut se payer, et pourquoi.** Si le Bureau doit
utiliser un cerveau emprunté avec ce budget de données et de calcul :
**LoRA** — meilleur compromis score/coût de stockage des trois régimes.
Mais la vraie recommandation, honnête, est différente : sur cette tâche
précise (témoignages courts, vocabulaire technique restreint, ~60k
exemples disponibles), **le CNN maison de la phase 8 reste le meilleur
choix dans l'absolu** — moins cher à entraîner, plus rapide, et meilleur
score. Le cerveau emprunté ne vaut le coût que sur des tâches où les
données d'apprentissage disponibles sont rares — ce qui n'est pas le cas
ici. Avec plus de données de fine-tuning ou plus d'époques (Colab, GPU),
l'écart se réduirait probablement ; ce n'est pas ce qui a été mesuré ici,
donc ce n'est pas ce que j'affirme.

### Phase 15 — le Conseil pose des questions, vous citez vos sources

**Architecture :** recherche (TF-IDF sur les 88 875 témoignages,
`TfidfVectorizer` + similarité cosinus) pour choisir *quoi* mettre dans le
budget parmi 88 875 candidats, sans les relire tous à chaque question ;
génération (modèle emprunté, `google/flan-t5-small`, instruction-suivi,
80M paramètres) pour répondre en langue naturelle à partir du contexte
retenu, jamais du fichier entier.

**Budget de texte : 800 caractères maximum par question**, rempli par les
relevés les plus proches de la question (score cosinus ≥ 0,08), jusqu'à 6
candidats. Question hors sujet ou aucun relevé assez proche → réponse
figée « nous n'avons pas ce relevé », sans appeler le modèle.

**Panne trouvée et corrigée, documentée parce qu'elle est instructive.**
Premier essai, prompt en français (instructions françaises + contexte
anglais) : **0 % des réponses sourcées** — le modèle se contentait de
réciter des morceaux de ses propres instructions (« *Reponds in one or two
phrases, in te basant UNIQUEMENT...* ») au lieu de répondre. `flan-t5-small`
est majoritairement instruction-tuné en anglais ; testé en direct avec un
prompt anglais sur un contexte anglais, il répond correctement et de façon
sourcée (« *bright orange fireball* » pour un contexte qui parle
justement de boule de feu orange). **Prompt basculé en anglais** (les
questions du Conseil restent en français dans le rapport, traduites en
interne avant d'être envoyées au modèle) — un seul changement, mesuré :

**8 questions figées avant toute mesure**, dont un piège volontaire (« Y
a-t-il des témoignages mentionnant des dauphins ou la mer profonde ? »,
hors sujet par construction).

| Résultat | Valeur |
|---|---|
| Proportion de réponses sourcées (proxy lexical, seuil 0,5) | **7/8 = 88 %** |
| Reproductibilité (même question deux fois → mêmes relevés cités) | **8/8, toutes reproductibles** |
| Budget respecté | oui, 800 caractères max, à chaque question |

**Le seul échec du proxy de sourcing est, sans surprise, le piège.** Pour
« dauphins / mer profonde », le modèle répond simplement « *dolphins* » —
il recopie le mot de la question plutôt que de dire « nous n'avons pas ce
relevé », alors qu'aucun des relevés retenus (score de similarité faible,
proche du seuil) n'en parle réellement. C'est exactement le mode d'échec
que le Bureau redoute : une réponse qui a l'air de répondre, sans support
réel. Le seuil de similarité (0,08) est trop permissif pour ce cas
précis ; le remonter réduirait ce risque au prix de refuser plus souvent
de répondre à des questions légitimes mais formulées différemment du
vocabulaire des témoignages — un compromis, pas un bug.

**Comparaison à la recherche naïve par mots présents dans la question :**
sur les 8 questions, la recherche naïve (comptage de mots partagés,
`naive_keyword_search`) trouve aussi 6 relevés à chaque fois — mais sans
aucun score de pertinence au-delà du compte brut, et surtout sans jamais
produire de réponse en langue naturelle ni de mécanisme de refus : elle
rendrait toujours quelque chose, y compris pour le piège des dauphins,
puisqu'elle ne sait pas dire « aucun résultat pertinent », seulement
« zéro mot en commun ». Le TF-IDF + génération offre en plus la citation
exacte des relevés et une phrase de réponse lisible sans coder qu'un
humain.

**Limite honnête sur le proxy de sourcing.** Le seuil « 0,5 de mots
pleins de la réponse retrouvés dans le contexte » est une mesure lexicale
automatique, pas un jugement humain de correction sémantique — un
conseiller humain reste la référence finale pour juger si une réponse
« yes » ou « no » sourcée est *effectivement* la bonne réponse à la
question posée, ce que ce proxy ne peut pas vérifier.

### Phase 16 — faire entrer le tout dans le vaisseau

**Marge annoncée avant toute optimisation** (figée dans
`src/phase16_vaisseau.py`, avant la première mesure, datée par le commit
qui l'introduit) : **accepter de perdre au maximum 0,02 d'accuracy**
(2 points) par rapport au régime LoRA de la phase 14 (0,3178). Plancher :
0,2978.

**Ce qui est livré aujourd'hui, tel quel :** le classifieur DistilBERT +
LoRA (rang 8, phase 14), poids LoRA **fusionnés** dans les couches
`q_lin`/`v_lin` d'origine (`W' = W + scale·A·B`) — un DistilBERT standard,
sans bagage d'entraînement à traîner, prêt pour l'inférence seule.

| | Avant (float32) | Après (quantification dynamique int8) | Facteur |
|---|---|---|---|
| Accuracy (test entier) | 0,3178 | 0,3076 | chute 0,0102 — **sous le plancher 0,2978, marge respectée** |
| Poids sur disque | 253,3 Mo | **131,7 Mo** | **1,92×** plus léger |
| Latence d'une réponse unique | 42,9 ms | 41,8 ms | 1,03× — quasiment inchangée |
| Débit (relevés/seconde, lot de 32) | 69,9 /s | **96,2 /s** | **1,38×** |

**La leçon que le Conseil voulait entendre.** Latence et débit *ne varient
pas ensemble* — mesuré, pas supposé. La quantification dynamique remplace
les multiplications flottantes des couches linéaires par des
multiplications entières 8 bits, ce qui réduit le travail par lot
(meilleur débit) sans réduire le nombre d'appels ni le travail
incompressible (chargement, tokenisation, un seul passage) d'une requête
isolée — d'où une latence individuelle presque inchangée alors que le
débit progresse nettement. Un système qui ne répond qu'à une question à la
fois ne verrait presque aucun gain ; un système qui traite un flux de
relevés en gagne un net.

**Direction explorée, retenue :** la quantification post-entraînement
(représenter les poids plus grossièrement, sans réentraîner) — c'est ce
qui est mesuré ci-dessus. **Direction non retenue, pour être honnête sur
où je me suis arrêté :** exporter vers un format qui s'exécute seul
(ONNX/TorchScript) aurait pu réduire encore la latence individuelle
(élimination du surcoût Python de l'appel `forward`), mais je n'ai pas eu
le temps de le mesurer proprement dans cette session — je l'aurais tenté
ensuite. La distillation vers un modèle beaucoup plus petit (troisième
piste suggérée) n'a pas été tentée non plus : elle suppose un budget de
calcul (un entraînement complet d'un second modèle) que je n'avais plus à
ce stade de la journée.

### Phase 17 — le faux témoignage

**Modèle emprunté :** `distilgpt2` (82M paramètres), causal, utilisé en
complétion few-shot (3 vrais témoignages en exemple, le modèle continue un
4ᵉ). **Seule marge d'action : la stratégie de décodage.** Aucune valeur
interne n'a bougé — vérifié par hachage SHA-256 de tous les paramètres
avant/après l'ensemble de la phase : **identique**.

**Les deux échecs, montrés :**
- **Glouton (`do_sample=False`)** : répète quasi mot pour mot le dernier
  exemple du prompt (« *I saw this sighting tonight... in the
  northeastern sky. **Right** and lower than the moon...* » — seul
  « Left » devient « Right »). Reconnaissable en deux secondes, exactement
  comme annoncé.
- **Température 2,5, aucun filtrage (`top_k=0, top_p=1.0`)** : bouillie de
  mots sans aucune syntaxe (« *along button pilot originatedave
  spot...digitalbackstree legs diffuse the spill...* »).

**Recherche méthodique du point utilisable**, quatre réglages testés,
température et `top_p` croissants avec pénalité de répétition :

| Réglage | Sortie |
|---|---|
| T=0,6 top_p=0,9 | cohérent mais un peu plat |
| **T=0,8 top_p=0,92 (retenu)** | « *The bright objects are flying close together, though they have not yet been seen but their wings fly out of shape...* » |
| T=1,0 top_p=0,95 | correct mais très court |
| T=1,2 top_p=0,9 | bascule vers l'incohérent (chiffres inventés : « *3050 ft/sec* ») |

**Réglage retenu : température 0,8, top_p 0,92, pénalité de répétition
1,3** — entre les deux échecs, pas trouvé par hasard mais par balayage
mesuré de la grille ci-dessus.

**Test en aveugle — et une deuxième panne trouvée et corrigée en cours de
route.** Premier essai : 100 vrais contre 6 faux dans le jeu de test → le
juge automatique (régression logistique sur TF-IDF, entraîné séparément)
obtient 94,3 % d'accuracy. Chiffre trompeur : **toujours répondre « vrai »
donne aussi 94,3 %** sur un jeu aussi déséquilibré (100/106) — exactement
le piège de la phase 6 de la partie 1, revenu sous une autre forme.
**Corrigé** : jeu de test rééquilibré à 15 vrais / 15 faux.

| Mesure (jeu équilibré) | Valeur |
|---|---|
| Accuracy du juge | **0,500** (= hasard pur) |
| Rappel sur les faux (démasqués) | **0,00** |
| Rappel sur les vrais (reconnus) | 1,00 |

**Rendu tel quel, y compris si c'est mauvais** (l'instruction est
explicite) : le juge automatique ne démasque **aucun** faux — il prédit
« vrai » à chaque fois. Deux lectures honnêtes, je ne tranche pas en
faveur de la plus flatteuse : soit les faux sont stylistiquement
convaincants, soit — plus probable, vu que le juge n'a que **15 exemples
de faux** pour apprendre — la régression logistique est trop peu entraînée
pour avoir appris quoi que ce soit d'utile, et son 0,500 est un
non-résultat plutôt qu'une victoire. **C'est un proxy automatique, pas le
test en aveugle humain que la phase demande réellement** : faute de
rater humain disponible dans cette session, le fichier
[phase17_tri_aveugle.txt](phase17_tri_aveugle.txt) contient les 30 textes
mélangés, sans étiquette, pour que le Conseil fasse le vrai test.
