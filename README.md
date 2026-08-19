# Le Bureau d'Analyse Terrestre — partie 2

Repo pour la partie 2 (attention, transformers, réutilisation de modèles) du
projet OVNI (transmission Klaxo-3).

## Lancer le projet

```bash
python -m venv .venv
.venv/Scripts/activate      # Windows
pip install -r requirements.txt
python src/phase0_heritage.py
```

Chaque phase a son propre script dans `src/`, numéroté (`phaseN_nom.py`),
qui se relance seul de bout en bout : téléchargement de la transmission
(si absente) puis calculs/entraînement/figures de la phase. Les résultats
chiffrés et les décisions sont dans [RAPPORT.md](RAPPORT.md).

Le fichier de données (`data/releves_klaxo3.csv`, ~15 Mo) n'est pas commité :
il est retéléchargé automatiquement au premier lancement.
