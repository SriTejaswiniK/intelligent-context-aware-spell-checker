"""Tokenization, error detection and the protected-token guard.

tokenize(text)          -> word tokens with character offsets. `Token.index` counts WORD tokens only
                           (punctuation is skipped) - `token_index` labels must use the same rule.
is_non_word(word)       -> True when the lower-cased word is not in the English vocabulary.
ProtectionGuard         -> decides which tokens must never be touched (NER, acronyms, camelCase, URLs,
                           numbers, domain glossary, proper-noun heuristics).
split_sentences(text)   -> (start, end) character spans of sentences.
"""
from __future__ import annotations

import os
import re as _re
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional, Set, Tuple

import regex as re
from symspellpy import Verbosity

from .candidates import get_vocab

# a word = letters/marks (any script, incl. Devanagari matras) with optional internal apostrophes
_WORD_RE = re.compile(r"[\p{L}\p{M}]+(?:['’][\p{L}\p{M}]+)*")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_SENT_RE = _re.compile(r"[^.!?\n]+(?:[.!?]+|\n|$)")

_DOMAIN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "domain_terms.txt")
_NER_LABELS = {"PERSON", "ORG", "GPE", "LOC", "NORP", "FAC", "PRODUCT", "EVENT", "WORK_OF_ART", "LAW", "LANGUAGE"}


@dataclass
class Token:
    text: str
    start: int
    end: int
    index: int   # index among word tokens


def tokenize(text: str) -> List[Token]:
    return [Token(m.group(), m.start(), m.end(), i) for i, m in enumerate(_WORD_RE.finditer(text))]


_ABBREV_END = _re.compile(r"(?:^|[\s(])(?:dr|mr|mrs|ms|prof|jr|sr|st|vs|etc|fig|eq|no|e\.g|i\.e)\.$", _re.IGNORECASE)


def split_sentences(text: str) -> List[Tuple[int, int]]:
    """(start, end) character spans of sentences. A period after a known abbreviation (Dr., Mr., e.g., vs.)
    does not end a sentence, so 'Dr. Rao' stays in one sentence (matters for name protection and context)."""
    spans: List[Tuple[int, int]] = []
    for m in _SENT_RE.finditer(text):
        if not m.group().strip():
            continue
        if spans and _ABBREV_END.search(text[spans[-1][0]:spans[-1][1]].rstrip()):
            spans[-1] = (spans[-1][0], m.end())      # previous "sentence" ended in an abbreviation: merge
        else:
            spans.append((m.start(), m.end()))
    return spans or [(0, len(text))]


def _norm(word: str) -> str:
    return word.replace("’", "'").lower()


def is_non_word(word: str) -> bool:
    w = _norm(word)
    v = get_vocab()
    if w in v:
        return False
    if w.endswith("'s") and w[:-2] in v:   # possessive: "student's"
        return False
    return True


@lru_cache(maxsize=1)
def load_domain_terms() -> frozenset:
    terms: Set[str] = set()
    if os.path.exists(_DOMAIN_PATH):
        with open(_DOMAIN_PATH, encoding="utf8") as f:
            for line in f:
                t = line.strip().lower()
                if t and not t.startswith("#"):
                    terms.add(t)
    return frozenset(terms)


class ProtectionGuard:
    """Returns {token.index: reason} for every token that must be skipped.

    spaCy (en_core_web_sm) is optional: if it is not installed the guard falls back to
    capitalisation heuristics only.
    """

    def __init__(self, use_spacy: bool = True):
        self.nlp = None
        if use_spacy:
            try:
                import spacy
                self.nlp = spacy.load("en_core_web_sm", exclude=["parser", "lemmatizer"])
            except Exception:   # model or spaCy missing -> heuristics only
                self.nlp = None

    def protected(self, text: str, tokens: List[Token]) -> Dict[int, str]:
        out: Dict[int, str] = {}
        url_spans = [m.span() for m in _URL_RE.finditer(text)]
        sent_starts = {s for s, _ in split_sentences(text)}
        first_tok_of_sentence = set()
        for tok in tokens:
            if any(a <= tok.start and tok.end <= b for a, b in url_spans):
                out[tok.index] = "URL or e-mail"
        # first word token at/after each sentence start
        for s in sent_starts:
            for tok in tokens:
                if tok.start >= s:
                    first_tok_of_sentence.add(tok.index)
                    break

        ent_at: Dict[int, str] = {}
        pos_at: Dict[int, str] = {}
        if self.nlp is not None and text.strip():
            doc = self.nlp(text)
            for ent in doc.ents:
                if ent.label_ in _NER_LABELS:
                    for t in ent:
                        ent_at[t.idx] = ent.label_
            for t in doc:
                pos_at[t.idx] = t.pos_

        domain = load_domain_terms()
        v = get_vocab()
        for tok in tokens:
            if tok.index in out:
                continue
            w = tok.text
            lw = _norm(w)
            before = text[tok.start - 1] if tok.start > 0 else " "
            after = text[tok.end] if tok.end < len(text) else " "
            if before.isdigit() or after.isdigit() or before == "_" or after == "_":
                out[tok.index] = "contains digits/underscore (identifier)"
            elif lw in domain:
                out[tok.index] = "domain glossary term"
            elif len(w) >= 2 and w.isupper() and w.isalpha():
                out[tok.index] = "acronym / all-caps"
            elif any(c.isupper() for c in w[1:]) and not w.isupper():
                out[tok.index] = "mixed-case identifier (e.g. DistilBERT)"
            elif w[0].isupper() and tok.start in ent_at:
                out[tok.index] = f"named entity ({ent_at[tok.start]})"
            elif w[0].isupper() and is_non_word(w):
                if tok.index not in first_tok_of_sentence:
                    out[tok.index] = "capitalised unknown word mid-sentence (likely proper noun)"
                elif pos_at.get(tok.start) == "PROPN" and not v.sym.lookup(
                        lw, Verbosity.ALL, max_edit_distance=1, include_unknown=False):
                    out[tok.index] = "proper noun (POS) with no close dictionary word"
        return out
