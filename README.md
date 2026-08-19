# Le Bureau d'Analyse Terrestre — partie 2

Repo pour la partie 2 (attention, transformers, réutilisation de modèles) du
projet OVNI (transmission Klaxo-3).

## Lancer le projet

```bash
python -m venv .venv
.venv/Scripts/activate      # Windows
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu

python src/run_all.py           # tout, d'une traite (~1h30-2h sur CPU)
# ou, phase par phase :
python src/phase0_heritage.py
```

Chaque phase a son propre script dans `src/`, numéroté (`phaseN_nom.py`),
qui se relance seul de bout en bout : téléchargement de la transmission
(si absente) puis calculs/entraînement/figures de la phase.
`src/run_all.py` les enchaîne toutes (0 à 17). Les résultats chiffrés et
les décisions sont dans [RAPPORT.md](RAPPORT.md) — une section par phase.

Le fichier de données (`data/releves_klaxo3.csv`, ~15 Mo) n'est pas commité :
il est retéléchargé automatiquement au premier lancement. L'acte 4
télécharge en plus trois modèles pré-entraînés depuis Hugging Face
(DistilBERT, flan-t5-small, distilgpt2), mis en cache localement.

## Structure

- **Acte 1** (phases 0-1) : reproduction des chiffres du dossier hérité,
  analyse du texte des témoignages.
- **Acte 2** (phases 2-9) : détecteur de forme (`comments` → `shape`), CNN
  1D maison, diagnostics de pannes, budget de calcul, vocabulaire interdit,
  interprétabilité.
- **Acte 3** (phases 10-13) : mécanisme d'attention codé à la main,
  encodage de position, coût quadratique, attention multi-têtes.
- **Acte 4** (phases 14-17) : modèle de langue emprunté (DistilBERT),
  fine-tuning (gelé/partiel/LoRA), question-réponse avec sources (RAG),
  compression, génération de texte.
