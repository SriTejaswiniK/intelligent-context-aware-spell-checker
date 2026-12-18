"""Lightweight code-mixing (English + Romanized Hindi) enhancement.

Two gates that stop the English model from "forcing" an English word onto Hindi text
(tha -> the, hai -> hay, kal -> kale):

  1. decide_before_ranking(): Unicode-script gate + Romanized-Hindi lexicon gate (data/hinglish_vocab.txt)
        - non-Latin script (e.g. Devanagari)                         -> bypass
        - token in lexicon and NOT an English word                   -> bypass (strong Hindi cue)
        - token in lexicon and ALSO an English word (main, agar...)  -> bypass only if the sentence is code-mixed
  2. low_english_fit(): after ranking, an English OOV token whose best English candidate is poor, inside a
        code-mixed sentence, is left alone (LID confidence gate) instead of being "corrected".

A sentence is code-mixed when it has >= 1 strong Hindi cue (lexicon word that is not English)
or >= 2 lexicon words in total.
"""
from __future__ import annotations

import os
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable, Set

from .candidates import get_vocab

_LEXICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "hinglish_vocab.txt")

LID_BYPASS_CONF = 0.85   # only auto-correct when P(English) is high enough


@lru_cache(maxsize=1)
def load_lexicon(path: str = _LEXICON_PATH) -> frozenset:
    words: Set[str] = set()
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            for line in f:
                w = line.strip().lower()
                if w and not w.startswith("#"):
                    words.add(w)
    return frozenset(words)


def script_of(token: str) -> str:
    """Dominant Unicode script of a token: LATIN, DEVANAGARI, ARABIC, ... or OTHER."""
    counts: dict = {}
    for ch in token:
        if not ch.isalpha() and not unicodedata.category(ch).startswith("M"):
            continue
        try:
            name = unicodedata.name(ch).split()[0]
        except ValueError:
            name = "OTHER"
        counts[name] = counts.get(name, 0) + 1
    return max(counts, key=counts.get) if counts else "OTHER"


def is_romanized_hindi(token: str) -> bool:
    return token.lower() in load_lexicon()


def is_strong_hindi_cue(token: str) -> bool:
    t = token.lower()
    return t in load_lexicon() and t not in get_vocab()


def is_code_mixed(sentence_tokens: Iterable[str]) -> bool:
    toks = [t.lower() for t in sentence_tokens]
    lex = [t for t in toks if t in load_lexicon()]
    cues = [t for t in lex if t not in get_vocab()]
    return len(cues) >= 1 or len(lex) >= 2


@dataclass
class GateDecision:
    bypass: bool
    reason: str = ""
    lid_conf: float = 0.0   # confidence that the token is NOT English


def decide_before_ranking(token: str, sentence_tokens: Iterable[str]) -> GateDecision:
    sentence_tokens = list(sentence_tokens)
    if script_of(token) not in ("LATIN", "OTHER"):
        return GateDecision(True, f"non-Latin script ({script_of(token).title()})", 1.0)
    t = token.lower()
    if t in load_lexicon():
        if t not in get_vocab():
            return GateDecision(True, "Romanized Hindi word (not an English word)", 0.95)
        if is_code_mixed(sentence_tokens):
            return GateDecision(True, "Romanized Hindi word in a code-mixed sentence", 0.80)
    return GateDecision(False)


def low_english_fit(sentence_tokens: Iterable[str], best_candidate_score: float, threshold: float = 0.60) -> GateDecision:
    """Post-ranking gate for OOV tokens that are not in the lexicon (e.g. 'jaunga' spelt 'jaaunga')."""
    if is_code_mixed(sentence_tokens) and best_candidate_score < threshold:
        return GateDecision(True, "no good English candidate in a code-mixed sentence", 0.70)
    return GateDecision(False)
