"""Conventional dictionary and edit-distance baseline for comparison."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from symspellpy import Verbosity

from .candidates import get_vocab
from .detector import ProtectionGuard, is_non_word, tokenize
from .ranker import match_case


class BaselineEngine:
    """Correct non-word errors using edit distance and dictionary frequency only."""

    def __init__(
        self,
        guard: Optional[ProtectionGuard] = None,
        top_k: int = 5,
    ):
        self.guard = guard or ProtectionGuard()
        self.top_k = top_k

    def check(self, text: str, multilingual: bool = False) -> Dict[str, Any]:
        started = time.perf_counter()
        vocab = get_vocab()
        tokens = tokenize(text)
        protected = self.guard.protected(text, tokens)
        issues: List[Dict[str, Any]] = []

        for token in tokens:
            if token.index in protected or not is_non_word(token.text):
                continue

            word = token.text.replace("’", "'").lower()
            max_distance = 1 if len(word) <= 3 else 2
            matches = vocab.sym.lookup(
                word,
                Verbosity.ALL,
                max_edit_distance=max_distance,
                include_unknown=False,
            )
            unique_matches = {
                match.term: match.distance
                for match in matches
                if match.term != word
            }
            ranked = sorted(
                unique_matches.items(),
                key=lambda item: (
                    item[1],
                    -vocab.counts.get(item[0], 0),
                    item[0],
                ),
            )

            candidates = []
            for candidate, distance in ranked[: self.top_k]:
                edit_score = max(
                    0.0,
                    1.0 - distance / max(len(word), len(candidate)),
                )
                candidates.append(
                    {
                        "word": match_case(token.text, candidate),
                        "score": round(edit_score, 4),
                        "features": {
                            "edit": round(edit_score, 4),
                            "phon": 0.0,
                            "context": 0.0,
                            "freq": round(vocab.freq_score(candidate), 4),
                        },
                    }
                )

            if candidates:
                suggestion = candidates[0]["word"]
                confidence = candidates[0]["score"]
                status = "corrected"
                explanation = (
                    "Non-word typo; the suggestion is the closest dictionary "
                    "match by edit distance, with frequency used to break ties."
                )
            else:
                suggestion = None
                confidence = 0.0
                status = "uncertain"
                explanation = (
                    "Non-word typo with no dictionary candidate within the "
                    "configured edit-distance limit."
                )

            issues.append(
                {
                    "id": f"i{token.index}",
                    "start": token.start,
                    "end": token.end,
                    "original": token.text,
                    "type": "non_word",
                    "status": status,
                    "suggestion": suggestion,
                    "confidence": round(confidence, 4),
                    "candidates": candidates,
                    "explanation": explanation,
                }
            )

        corrected = text
        for issue in sorted(issues, key=lambda item: -item["start"]):
            if issue["status"] == "corrected":
                corrected = (
                    corrected[: issue["start"]]
                    + issue["suggestion"]
                    + corrected[issue["end"] :]
                )

        return {
            "original_text": text,
            "corrected_text": corrected,
            "issues": issues,
            "meta": {
                "engine": "baseline",
                "scorer": "dictionary-edit-distance",
                "multilingual": False,
                "multilingual_requested": multilingual,
                "latency_ms": int((time.perf_counter() - started) * 1000),
            },
        }
