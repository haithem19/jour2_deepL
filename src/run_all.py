"""Lance l'intégralité du projet, phase par phase, d'une traite.

Du téléchargement de la transmission (phase 0) au faux témoignage
(phase 17). Sur machine sans accélérateur, compter 1h30 à 2h : plusieurs
phases entraînent des réseaux (actes 2 et 3) ou un modèle de langue emprunté
(acte 4) sur CPU. Chaque phaseN_*.py reste utilisable seul, en le lançant
directement -- ce script ne fait qu'appeler leurs main() dans l'ordre.
"""
import importlib
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

PHASES = [
    ("Phase 0",  "phase0_heritage"),
    ("Phase 2",  "phase2_acceptance"),
    ("Phase 3",  "phase3_baseline"),
    ("Phase 4",  "phase4_carnet_pannes"),
    ("Phase 5",  "phase5_budget"),
    ("Phase 6",  "phase6_champ_vision"),
    ("Phase 7",  "phase7_batch4"),
    ("Phase 8",  "phase8_mots_interdits"),
    ("Phase 9",  "phase9_comptes"),
    ("Phase 10", "phase10_attention"),
    ("Phase 11", "phase11_ordre"),
    ("Phase 12", "phase12_facture"),
    ("Phase 13", "phase13_deux_tetes"),
    ("Phase 14", "phase14_cerveau_emprunte"),
    ("Phase 15", "phase15_rag"),
    ("Phase 16", "phase16_vaisseau"),
    ("Phase 17", "phase17_faux_temoignage"),
]


def main():
    t0 = time.time()
    for label, module_name in PHASES:
        print(f"\n{'='*70}\n{label} ({module_name})\n{'='*70}")
        mod = importlib.import_module(module_name)
        mod.main()
    print(f"\nTerminé. Temps total: {(time.time()-t0)/60:.1f} min")


if __name__ == "__main__":
    main()
