"""Lightweight code-mixing (English + Romanized Hindi) enhancement.

Two gates that stop the English model from "forcing" an English word onto Hindi text
(tha -> the, hai -> hay, kal -> kale):

  1. decide_before_ranking(): Unicode-script gate + Romanized-Hindi lexicon gate (data/hinglish_vocab.txt)
        - non-Latin script (e.g. Devanagari)                                  -> bypass
        - lexicon word AND >= 1 other lexicon word in the sentence (code-mixed) -> bypass
          (covers words that are also English: main, agar, ...)
  2. low_english_fit(): after candidate generation, an English-OOV token in a sentence with Hindi evidence is left
        alone unless it LOOKS LIKE AN ENGLISH TYPO (best candidate 1 edit away, word >= 4 letters).
        So 'tomorow' in a Hinglish sentence is still corrected, while 'plz' / 'kl' / 'rhe' are not "corrected".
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


def _others(token: str, sentence_tokens: Iterable[str]) -> list:
    """Lower-cased sentence tokens with one occurrence of `token` removed."""
    toks = [t.lower() for t in sentence_tokens]
    try:
        toks.remove(token.lower())
    except ValueError:
        pass
    return toks


def n_lexicon_tokens(tokens: Iterable[str]) -> int:
    lex = load_lexicon()
    return sum(1 for t in tokens if t.lower() in lex)


def is_code_mixed(sentence_tokens: Iterable[str]) -> bool:
    """>= 2 Romanized-Hindi lexicon words in the sentence (one stray lexicon hit is not enough: lexicon words can
    collide with English typos, e.g. 'lage' = Hindi 'lage' but also a typo of 'large')."""
    return n_lexicon_tokens(sentence_tokens) >= 2


def looks_like_english_typo(edit_dist: int, word_len: int) -> bool:
    """An OOV token is treated as an English typo only when its best English candidate is ONE edit away and the word is
    long enough for that to be meaningful (distance-1 neighbours of 1-3 letter tokens are mostly noise)."""
    return edit_dist <= 1 and word_len >= 4


@dataclass
class GateDecision:
    bypass: bool
    reason: str = ""
    lid_conf: float = 0.0   # confidence that the token is NOT English


def decide_before_ranking(token: str, sentence_tokens: Iterable[str]) -> GateDecision:
    """Gate applied BEFORE candidate generation (cheap, lexicon/script based)."""
    sentence_tokens = list(sentence_tokens)
    if script_of(token) not in ("LATIN", "OTHER"):
        return GateDecision(True, f"non-Latin script ({script_of(token).title()})", 1.0)
    t = token.lower()
    if t in load_lexicon() and n_lexicon_tokens(_others(token, sentence_tokens)) >= 1:
        # the token AND at least one other word of the sentence are Romanized Hindi -> code-mixed sentence
        if t not in get_vocab():
            return GateDecision(True, "Romanized Hindi word (not an English word) in a code-mixed sentence", 0.95)
        return GateDecision(True, "Romanized Hindi word in a code-mixed sentence", 0.80)
    return GateDecision(False)


def low_english_fit(sentence_tokens: Iterable[str], best_edit_dist: int, word_len: int) -> GateDecision:
    """Gate applied AFTER candidate generation, only for English-OOV tokens: if the sentence shows Hindi evidence
    (>= 1 lexicon word) and the token does not look like an English typo, leave it alone (LID confidence gate)."""
    if n_lexicon_tokens(sentence_tokens) >= 1 and not looks_like_english_typo(best_edit_dist, word_len):
        return GateDecision(True, "no close English candidate in a sentence with Hindi evidence", 0.70)
    return GateDecision(False)
