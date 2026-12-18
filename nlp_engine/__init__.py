"""Engine factory. Every engine exposes check(text, multilingual=False) -> contract dict."""
import os


def get_engine(name: str = "proposed"):
    if os.environ.get("MOCK_ENGINE") == "1":
        from .mock import MockEngine
        return MockEngine()
    if name == "baseline":
        from .baseline import BaselineEngine
        return BaselineEngine()
    from .ranker import ProposedEngine
    return ProposedEngine()
