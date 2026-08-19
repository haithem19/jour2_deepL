"""Phase 17 : le faux témoignage.

Seule marge d'action autorisee : la strategie de decodage (temperature,
top-k/top-p, penalite de repetition). Aucune valeur interne du modele
emprunte (distilgpt2) n'est touchee -- verifie par hash des poids avant/
apres. Deux echecs montres, un reglage retenu, teste en aveugle contre de
vrais temoignages via un juge automatique (limite documentee : pas un
humain, faute de rater disponible dans cette session).
"""
import hashlib
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8")

import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from transformers import AutoModelForCausalLM, AutoTokenizer

from data_utils import load_raw
from tokenizer import tokenize

MODEL_NAME = "distilgpt2"
FEW_SHOT_N = 3
N_FAKES = 30


def weights_hash(model):
    h = hashlib.sha256()
    for p in model.parameters():
        h.update(p.detach().cpu().numpy().tobytes())
    return h.hexdigest()


def build_prompt(examples):
    lines = [f"UFO witness report #{i+1}: {t.strip()}" for i, t in enumerate(examples)]
    lines.append(f"UFO witness report #{len(examples)+1}:")
    return "\n".join(lines)


def generate(model, tok, prompt, **gen_kwargs):
    inputs = tok(prompt, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=40, pad_token_id=tok.eos_token_id, **gen_kwargs)
    text = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    # coupe a la premiere ligne / prochain "UFO witness report" si le modele continue au-dela
    text = text.split("\n")[0].split("UFO witness report")[0].strip()
    return text


def main():
    torch.manual_seed(0)
    random.seed(0)

    df = load_raw()
    comments = df["comments"].fillna("")
    comments = comments[comments.str.len().between(40, 135)].reset_index(drop=True)

    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)
    model.eval()
    hash_before = weights_hash(model)

    few_shot = comments.sample(n=FEW_SHOT_N, random_state=1).tolist()
    prompt = build_prompt(few_shot)
    print("Prompt (few-shot, jamais modifié) :")
    print(prompt)

    print("\n=== Échec 1 : glouton / température quasi nulle (répétitif) ===")
    greedy_out = generate(model, tok, prompt, do_sample=False, repetition_penalty=1.0)
    print(repr(greedy_out))

    print("\n=== Échec 2 : température très haute, pas de filtrage (incohérent) ===")
    torch.manual_seed(0)
    wild_out = generate(model, tok, prompt, do_sample=True, temperature=2.5, top_k=0, top_p=1.0)
    print(repr(wild_out))

    print("\n=== Réglage retenu : recherche méthodique ===")
    grid = [
        {"temperature": 0.6, "top_p": 0.9, "repetition_penalty": 1.2},
        {"temperature": 0.8, "top_p": 0.92, "repetition_penalty": 1.3},
        {"temperature": 1.0, "top_p": 0.95, "repetition_penalty": 1.3},
        {"temperature": 1.2, "top_p": 0.9, "repetition_penalty": 1.2},
    ]
    for cfg in grid:
        torch.manual_seed(0)
        out = generate(model, tok, prompt, do_sample=True, **cfg)
        print(f"{cfg} -> {out!r}")

    retenu = {"temperature": 0.8, "top_p": 0.92, "repetition_penalty": 1.3}
    print(f"\nRéglage retenu: {retenu}")

    hash_after = weights_hash(model)
    print(f"\nPoids du modèle inchangés (hash identique) : {hash_before == hash_after}")

    # --- generation des faux pour le test en aveugle ---
    fakes = []
    for i in range(N_FAKES):
        torch.manual_seed(100 + i)
        few_shot_i = comments.sample(n=FEW_SHOT_N, random_state=100 + i).tolist()
        p = build_prompt(few_shot_i)
        out = generate(model, tok, p, do_sample=True, **retenu)
        if len(out) > 20:
            fakes.append(out)
    print(f"\n{len(fakes)} faux témoignages générés.")
    for f in fakes[:5]:
        print(" -", f)

    # --- test en aveugle : juge automatique (PAS un humain, limite assumee) ---
    # Jeu de test EQUILIBRE (autant de vrais que de faux) : avec 100 vrais
    # pour 6 faux, une accuracy brute serait quasi identique au reflexe
    # "toujours repondre vrai" (94,3%) et ne prouverait rien -- c'est
    # exactement le piege de la phase 6 de la partie 1, on ne le refait pas.
    reals_train, reals_pool_rest = train_test_split(
        comments.sample(n=200, random_state=2).tolist(), test_size=0.5, random_state=2)
    fakes_train, fakes_test = train_test_split(fakes, test_size=0.5, random_state=2) if len(fakes) > 4 else (fakes[:len(fakes)//2], fakes[len(fakes)//2:])
    reals_test = reals_pool_rest[:len(fakes_test)]  # meme effectif que les faux

    X_train = reals_train + fakes_train
    y_train = [0] * len(reals_train) + [1] * len(fakes_train)
    X_test = reals_test + fakes_test
    y_test = [0] * len(reals_test) + [1] * len(fakes_test)

    order = list(range(len(X_test)))
    random.shuffle(order)
    X_test_shuffled = [X_test[i] for i in order]
    y_test_shuffled = [y_test[i] for i in order]

    vec = TfidfVectorizer(tokenizer=tokenize, lowercase=False, min_df=1)
    Xtr = vec.fit_transform(X_train)
    Xte = vec.transform(X_test_shuffled)
    juge = LogisticRegression(max_iter=500)
    juge.fit(Xtr, y_train)
    preds = juge.predict(Xte)
    acc = accuracy_score(y_test_shuffled, preds)

    y_arr, p_arr = torch.tensor(y_test_shuffled), torch.tensor(preds)
    recall_fake = ((p_arr == 1) & (y_arr == 1)).sum().item() / max((y_arr == 1).sum().item(), 1)
    recall_real = ((p_arr == 0) & (y_arr == 0)).sum().item() / max((y_arr == 0).sum().item(), 1)

    print(f"\n=== Résultat du tri en aveugle (juge automatique, PAS un humain) ===")
    print(f"Taille du tri: {len(X_test_shuffled)} textes, ÉQUILIBRÉ ({y_test_shuffled.count(0)} vrais, {y_test_shuffled.count(1)} faux)")
    print(f"Accuracy du juge à distinguer vrai/faux: {acc:.3f}  (0,5 = indiscernable, 1,0 = parfaitement démasqué)")
    print(f"Rappel sur les faux (faux correctement démasqués): {recall_fake:.2f}")
    print(f"Rappel sur les vrais (vrais correctement reconnus): {recall_real:.2f}")
    print("Limite assumée : aucun rater humain disponible dans cette session ; c'est un proxy automatique, "
          "pas le test en aveugle humain que la phase demande vraiment. Le fichier ci-dessous permet de le refaire "
          "à la main, sans savoir lesquels sont lesquels avant de les avoir tous lus.")

    out_path = os.path.join(os.path.dirname(__file__), "..", "phase17_tri_aveugle.txt")
    with open(out_path, "w", encoding="utf-8") as fp:
        for i, text in enumerate(X_test_shuffled):
            fp.write(f"{i+1}. {text}\n")
    print(f"\nFichier de tri (mélangé, sans étiquette) écrit dans {out_path}")


if __name__ == "__main__":
    main()
