"""Vocabulary + candidate generation.

Candidates = (Damerau-Levenshtein edit distance <= k)  U  (Double Metaphone phonetic matches)
             U  (small confusion sets for real-word errors, e.g. their/there/they're).

Per-candidate lexical features are all in [0, 1]:
    s_edit = 1 - DL(w, c) / max(|w|, |c|)
    s_phon = best graded Double Metaphone code similarity, 1 - DL(code_w, code_c) / max(len) (1.0 = same sound)
    s_freq = log10(count(c)) / log10(max_count)
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional

from metaphone import doublemetaphone
from symspellpy import SymSpell, Verbosity
from symspellpy.editdistance import DistanceAlgorithm, EditDistance

# Contractions are not in every word list, so we add them with a fixed (high) count.
CONTRACTIONS = [
    "i'm", "i've", "i'll", "i'd", "you're", "you've", "you'll", "you'd", "he's", "she's",
    "it's", "we're", "we've", "we'll", "they're", "they've", "they'll", "that's", "there's",
    "what's", "who's", "don't", "doesn't", "didn't", "isn't", "aren't", "wasn't", "weren't",
    "won't", "wouldn't", "can't", "couldn't", "shouldn't", "haven't", "hasn't", "hadn't",
    "let's", "who're",
]
_CONTRACTION_COUNT = 300_000_000

# Real-word confusion sets: valid words that are commonly swapped for one another.
_CONFUSION_GROUPS = [
    ["their", "there", "they're"], ["your", "you're"], ["its", "it's"], ["to", "too", "two"],
    ["then", "than"], ["affect", "effect"], ["accept", "except"], ["lose", "loose"],
    ["weather", "whether"], ["where", "were", "wear", "we're"], ["whose", "who's"],
    ["principal", "principle"], ["quiet", "quite"], ["advice", "advise"], ["breath", "breathe"],
    ["desert", "dessert"], ["hear", "here"], ["know", "no", "now"], ["new", "knew"],
    ["write", "right"], ["site", "sight", "cite"], ["pass", "past"], ["peace", "piece"],
    ["whole", "hole"], ["brake", "break"], ["complement", "compliment"], ["stationary", "stationery"],
    ["from", "form"], ["of", "off"], ["are", "our"], ["buy", "by", "bye"], ["be", "bee"],
    ["threw", "through"], ["allowed", "aloud"], ["bare", "bear"], ["dear", "deer"],
    ["fair", "fare"], ["flour", "flower"], ["mail", "male"], ["meat", "meet"], ["plain", "plane"],
    ["sea", "see"], ["son", "sun"], ["steal", "steel"], ["wait", "weight"], ["wood", "would"],
]
_CONFUSION: Dict[str, List[str]] = {}
for _g in _CONFUSION_GROUPS:
    for _w in _g:
        _CONFUSION.setdefault(_w, [])
        _CONFUSION[_w] += [x for x in _g if x != _w and x not in _CONFUSION[_w]]


@dataclass
class Candidate:
    word: str
    edit_dist: int
    s_edit: float
    s_phon: float
    s_freq: float
    source: str  # "edit" | "phonetic" | "confusion" (first source that produced it)


class Vocabulary:
    """English vocabulary with counts, a SymSpell index and a Double Metaphone index."""

    MAX_EDIT = 2

    def __init__(self, dictionary_path: Optional[str] = None, extra_words_path: Optional[str] = None):
        import symspellpy
        path = dictionary_path or os.path.join(os.path.dirname(symspellpy.__file__),
                                               "frequency_dictionary_en_82_765.txt")
        self.counts: Dict[str, int] = {}
        with open(path, encoding="utf8") as f:
            for line in f:
                parts = line.split()
                if len(parts) == 2 and parts[1].isdigit():
                    self.counts[parts[0]] = int(parts[1])
        for c in CONTRACTIONS:
            self.counts.setdefault(c, _CONTRACTION_COUNT)
        if extra_words_path and os.path.exists(extra_words_path):
            # domain glossary: lets typos like "tokenizr" be corrected TO glossary terms.
            # Terms < 5 letters (acronyms such as lid, ner, pos) are not added - they would become noisy candidates.
            with open(extra_words_path, encoding="utf8") as f:
                for line in f:
                    w = line.strip().lower()
                    if len(w) >= 5 and w.isalpha() and not w.startswith("#"):
                        self.counts.setdefault(w, _CONTRACTION_COUNT)

        self._log_max = math.log10(max(self.counts.values()))
        self.sym = SymSpell(max_dictionary_edit_distance=self.MAX_EDIT, prefix_length=7)
        for w, c in self.counts.items():
            self.sym.create_dictionary_entry(w, c)
        self._dl = EditDistance(DistanceAlgorithm.DAMERAU_OSA)

        # phonetic index: metaphone code -> words
        self._phon_index: Dict[str, List[str]] = {}
        self._codes: Dict[str, tuple] = {}
        for w in self.counts:
            if len(w) < 2:
                continue
            p, s = doublemetaphone(w)
            self._codes[w] = (p, s)
            for code in {p, s} - {""}:
                self._phon_index.setdefault(code, []).append(w)

    # ---- basic lookups -------------------------------------------------
    def __contains__(self, word: str) -> bool:
        return word.lower() in self.counts

    def freq_score(self, word: str) -> float:
        c = self.counts.get(word.lower(), 0)
        return math.log10(c) / self._log_max if c > 1 else 0.0

    def edit_distance(self, a: str, b: str) -> int:
        d = self._dl.compare(a, b, 10)
        return 10 if d < 0 else d

    def codes(self, word: str) -> tuple:
        return self._codes.get(word) or doublemetaphone(word)

    def phonetic_similarity(self, codes_a: tuple, codes_b: tuple) -> float:
        """Graded Double Metaphone similarity in [0,1]: best over primary/secondary code pairs of
        1 - DL(code_a, code_b) / max(len). Exact code match = 1.0.

        (A 0 / 0.5 / 1 match flag was too coarse: one dropped letter changes the code, so the TRUE word
        scored 0 while an unrelated word with an identical code scored 1, e.g. comuter -> commuter.)"""
        best = 0.0
        for a in (c for c in codes_a if c):
            for b in (c for c in codes_b if c):
                d = self.edit_distance(a, b)
                best = max(best, 1.0 - d / max(len(a), len(b)))
        return max(0.0, best)


@lru_cache(maxsize=1)
def get_vocab() -> Vocabulary:
    here = os.path.dirname(os.path.abspath(__file__))
    return Vocabulary(extra_words_path=os.path.join(here, "..", "data", "domain_terms.txt"))


def generate_candidates(word: str, max_edit: int = 2, max_phonetic: int = 8, use_confusion: bool = True,
                        max_total: int = 15, vocab: Optional[Vocabulary] = None) -> List[Candidate]:
    """Return up to `max_total` candidates for `word` (lower-cased), excluding `word` itself.

    max_edit is capped at 1 for words of <= 3 letters (distance-2 neighbours of short words are noise).
    Candidates are pre-ranked by the context-free part of the score so the (expensive) MLM only sees the best ones.
    """
    v = vocab or get_vocab()
    w = word.lower()
    k = min(max_edit, v.MAX_EDIT, 1 if len(w) <= 3 else 2)
    found: Dict[str, str] = {}

    if k > 0:
        for s in v.sym.lookup(w, Verbosity.ALL, max_edit_distance=k, include_unknown=False):
            if s.term != w:
                found.setdefault(s.term, "edit")

    wcodes = v.codes(w)
    phon = []
    for code in {c for c in wcodes if c}:
        for cand in v._phon_index.get(code, []):
            if cand != w and cand not in found and abs(len(cand) - len(w)) <= 3:
                if v.edit_distance(w, cand) <= 3:
                    phon.append(cand)
    phon.sort(key=lambda x: -v.counts[x])
    for cand in phon[:max_phonetic]:
        found.setdefault(cand, "phonetic")

    if use_confusion:
        for cand in _CONFUSION.get(w, []):
            if cand in v.counts:
                found.setdefault(cand, "confusion")

    out: List[Candidate] = []
    for cand, src in found.items():
        d = v.edit_distance(w, cand)
        out.append(Candidate(
            word=cand, edit_dist=d,
            s_edit=max(0.0, 1 - d / max(len(w), len(cand))),
            s_phon=v.phonetic_similarity(wcodes, v.codes(cand)),
            s_freq=v.freq_score(cand), source=src))

    # context-free pre-rank (same relative weights as the final score, minus the MLM term)
    out.sort(key=lambda c: -(0.30 * c.s_edit + 0.15 * c.s_phon + 0.10 * c.s_freq)
             - (0.2 if c.source == "confusion" else 0.0))
    return out[:max_total]
