"""Deterministic lightweight engine used only for API smoke tests (MOCK_ENGINE=1)."""
from __future__ import annotations

from typing import Any, Dict

from .detector import tokenize


class MockEngine:
    """Return a predictable response without loading dictionaries or ML models."""

    def check(self, text: str, multilingual: bool = False) -> Dict[str, Any]:
        corrected = text
        issues = []
        replacements = {"teh": "the", "recieve": "receive", "adn": "and"}
        tokens = tokenize(text)
        for token in tokens:
            replacement = replacements.get(token.text.lower())
            if replacement is None:
                continue
            if token.text[:1].isupper():
                replacement = replacement.capitalize()
            issues.append({
                "id": f"i{token.index}", "start": token.start, "end": token.end,
                "original": token.text, "type": "non_word", "status": "corrected",
                "suggestion": replacement, "confidence": 1.0,
                "candidates": [{"word": replacement, "score": 1.0,
                                "features": {"edit": 1.0, "phon": 0.0, "context": 0.0, "freq": 0.0}}],
                "explanation": "Deterministic mock replacement for API smoke testing.",
            })
        for issue in sorted(issues, key=lambda item: -item["start"]):
            corrected = corrected[:issue["start"]] + issue["suggestion"] + corrected[issue["end"]:]
        return {"original_text": text, "corrected_text": corrected, "issues": issues,
                "meta": {"engine": "mock", "scorer": "deterministic-mock",
                         "multilingual": multilingual}}
