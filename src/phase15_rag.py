"""Phase 15 : le Conseil pose des questions, vous citez vos sources.

Recherche (TF-IDF sur les 88 875 témoignages) + génération (modèle
emprunté, flan-t5-small, deja instruction-suivi donc adapte a repondre
"a partir du contexte fourni") + citation des relevés retenus. Budget de
texte fixe, questions figées avant toute mesure.
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from data_utils import load_raw
from tokenizer import tokenize

GEN_MODEL_NAME = "google/flan-t5-small"
TEXT_BUDGET_CHARS = 800          # budget fixe de texte de contexte, jamais dépassé
TOP_K = 6                        # nb max de relevés candidats avant application du budget
SIM_THRESHOLD = 0.08             # en dessous : on considère qu'il n'y a pas de relevé pertinent

# Liste de questions figée AVANT toute mesure (ne bouge plus après ce commit).
# (français, anglais) : la recherche TF-IDF se fait sur le français ou
# l'anglais selon la question posée au Conseil, mais le PROMPT envoyé au
# modèle emprunté est en anglais -- flan-t5-small, testé en direct,
# répond correctement en anglais ("bright orange fireball", grounded) et se
# met à réciter ses propres instructions dès qu'on lui parle français
# (mesuré : 0/8 réponses sourcées). Documenté en phase 15 du rapport.
QUESTIONS = [
    ("Est-ce que les apparitions au-dessus des zones habitées ont une forme particulière ?",
     "Do sightings over populated areas have a particular shape?"),
    ("Que décrivent les témoins qui parlent de bruit ?",
     "What do witnesses who mention noise describe?"),
    ("Quelles formes sont associées à des lumières changeant de couleur ?",
     "Which shapes are associated with lights changing color?"),
    ("Les témoins mentionnent-ils des feux d'artifice le 4 juillet ?",
     "Do witnesses mention fireworks on July 4th?"),
    ("Que rapportent les témoins qui observent depuis un balcon ?",
     "What do witnesses observing from a balcony report?"),
    ("Y a-t-il des témoignages mentionnant des dauphins ou la mer profonde ?",  # piège : hors sujet
     "Are there testimonies mentioning dolphins or the deep sea?"),
    ("Que décrivent les témoins qui parlent d'un objet triangulaire silencieux ?",
     "What do witnesses describing a silent triangular object report?"),
    ("Les témoins parlent-ils d'objets qui changent de trajectoire brusquement ?",
     "Do witnesses report objects that change direction abruptly?"),
]


class RAGIndex:
    def __init__(self, comments):
        self.comments = comments.reset_index(drop=True)
        self.vectorizer = TfidfVectorizer(tokenizer=tokenize, lowercase=False,
                                           min_df=3, max_features=20000)
        self.matrix = self.vectorizer.fit_transform(self.comments)

    def retrieve(self, question, k=TOP_K):
        qvec = self.vectorizer.transform([question])
        sims = cosine_similarity(qvec, self.matrix)[0]
        order = np.argsort(-sims)[:k]
        results = [(int(i), float(sims[i])) for i in order if sims[i] >= SIM_THRESHOLD]
        return results

    def budget_context(self, hits, budget_chars=TEXT_BUDGET_CHARS):
        context, used_ids, total = [], [], 0
        for idx, score in hits:
            text = self.comments.iloc[idx].strip()
            if not text:
                continue
            piece = f"[#{idx}] {text}"
            if total + len(piece) > budget_chars and context:
                break
            context.append(piece)
            used_ids.append(idx)
            total += len(piece)
        return "\n".join(context), used_ids


def naive_keyword_search(index, question, k=TOP_K):
    """Baseline : relevés qui contiennent le plus de mots de la question, tels quels."""
    q_words = set(tokenize(question))
    scores = []
    for i, text in enumerate(index.comments):
        words = set(tokenize(text))
        scores.append(len(q_words & words))
    order = np.argsort(-np.array(scores))[:k]
    return [(int(i), float(scores[i])) for i in order if scores[i] > 0]


def groundedness(answer, context):
    """Proxy automatique de sourcing (pas un jugement humain) : proportion
    des mots pleins (>=4 lettres) de la reponse qui apparaissent aussi dans
    le contexte fourni au modele."""
    ans_words = [w for w in tokenize(answer) if len(w) >= 4]
    if not ans_words:
        return 1.0
    ctx_words = set(tokenize(context))
    hits = sum(1 for w in ans_words if w in ctx_words)
    return hits / len(ans_words)


def main():
    df = load_raw()
    comments = df["comments"].fillna("")

    print(f"Construction de l'index TF-IDF sur {len(comments)} témoignages...")
    index = RAGIndex(comments)

    gen_tok = AutoTokenizer.from_pretrained(GEN_MODEL_NAME)
    gen_model = AutoModelForSeq2SeqLM.from_pretrained(GEN_MODEL_NAME)
    gen_model.eval()

    results = []
    for q_fr, q_en in QUESTIONS:
        hits = index.retrieve(q_en)
        if not hits:
            answer = "nous n'avons pas ce relevé"
            used_ids, context = [], ""
        else:
            context, used_ids = index.budget_context(hits)
            prompt = (f"Context (UFO witness excerpts, IDs in brackets):\n{context}\n\n"
                      f"Question: {q_en}\n"
                      f"Answer in one sentence, using ONLY the context above. "
                      f"If the context does not answer the question, say 'no matching record'.\nAnswer:")
            inputs = gen_tok(prompt, return_tensors="pt", truncation=True, max_length=512)
            out = gen_model.generate(**inputs, max_new_tokens=60, do_sample=False)
            answer = gen_tok.decode(out[0], skip_special_tokens=True)
            if "no matching record" in answer.lower():
                answer = "nous n'avons pas ce relevé"

        # deuxieme passage : verifie la reproductibilite (mêmes relevés cités)
        hits2 = index.retrieve(q_en)
        used_ids2, _ = index.budget_context(hits2) if hits2 else ([], "")
        reproductible = used_ids == ([i for i, _ in hits2][:len(used_ids)] if hits2 else [])

        g = groundedness(answer, context) if context else 1.0

        # baseline naive
        naive_hits = naive_keyword_search(index, q_en)

        results.append({
            "question": q_fr, "answer": answer, "used_ids": used_ids,
            "groundedness": g, "reproductible": reproductible,
            "n_naive_hits": len(naive_hits),
        })

        print(f"\nQ: {q_fr}")
        print(f"R: {answer}")
        print(f"Relevés cités: {used_ids}")
        print(f"Groundedness (proxy lexical): {g:.2f}  |  reproductible: {reproductible}  |  baseline naïve trouve {len(naive_hits)} relevés")

    n_sourced = sum(1 for r in results if r["groundedness"] >= 0.5 or r["answer"] == "nous n'avons pas ce relevé")
    n_no_answer_correctly = sum(1 for r in results if r["used_ids"] == [] and r["answer"] == "nous n'avons pas ce relevé")
    print(f"\n=== Résumé ===")
    print(f"Proportion de réponses correctement sourcées (proxy, seuil 0,5): {n_sourced}/{len(results)} = {n_sourced/len(results)*100:.0f}%")
    print(f"Toutes reproductibles (mêmes relevés à la 2e question posée): {all(r['reproductible'] for r in results)}")
    print(f"Budget de texte utilisé: {TEXT_BUDGET_CHARS} caractères max par question")


if __name__ == "__main__":
    main()
