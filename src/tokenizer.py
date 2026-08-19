"""Tokenisation utilisee pour toute la tache 'comments -> shape' (actes 2 et 3).

Decoupage simple et reproductible : minuscules, entites HTML decodees,
mots et ponctuation separes par une regex. Le vocabulaire se construit une
seule fois, sur la partie apprentissage uniquement (jamais sur test/val),
pour ne pas faire fuir d'information de la decoupe.
"""
import html
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?|[^\sa-z0-9]", re.IGNORECASE)

PAD, UNK = "<pad>", "<unk>"


def tokenize(text):
    if not isinstance(text, str):
        return []
    text = html.unescape(text)
    text = text.lower()
    return TOKEN_RE.findall(text)


class Vocab:
    def __init__(self, tokens_iterable, min_freq=2, max_size=8000):
        counter = Counter()
        for toks in tokens_iterable:
            counter.update(toks)
        self.itos = [PAD, UNK] + [
            tok for tok, freq in counter.most_common(max_size) if freq >= min_freq
        ]
        self.stoi = {tok: i for i, tok in enumerate(self.itos)}

    def __len__(self):
        return len(self.itos)

    def encode(self, tokens):
        unk = self.stoi[UNK]
        return [self.stoi.get(t, unk) for t in tokens]

    def encode_text(self, text):
        return self.encode(tokenize(text))
