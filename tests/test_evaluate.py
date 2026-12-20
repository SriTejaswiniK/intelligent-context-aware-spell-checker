"""Unit tests for evaluate.py: metric formulas on a hand-computed toy example."""
import json

from evaluate import evaluate
from nlp_engine.detector import tokenize


class ScriptedEngine:
    """Returns exactly the issues we script, by (sentence, word) -> (suggestion, status)."""
    scorer = None

    def __init__(self, script):
        self.script = script

    def check(self, text, multilingual=False):
        issues, corrected = [], text
        for t in tokenize(text):
            if (text, t.text) in self.script:
                sug, status = self.script[(text, t.text)]
                issues.append({"id": f"i{t.index}", "start": t.start, "end": t.end, "original": t.text,
                               "type": "non_word", "status": status, "suggestion": sug, "confidence": 0.5,
                               "candidates": [{"word": sug, "score": 0.5, "features": {}}], "explanation": ""})
        for i in sorted(issues, key=lambda i: -i["start"]):
            if i["status"] == "corrected":
                corrected = corrected[:i["start"]] + i["suggestion"] + corrected[i["end"]:]
        return {"original_text": text, "corrected_text": corrected, "issues": issues, "meta": {}}


def test_metrics_match_hand_computation(tmp_path):
    s1, s2 = "I recieve teh book", "Good day"
    data = {"sentences": [
        {"id": "a", "category": "x", "input": s1, "expected": "I receive the book",
         "errors": [{"token_index": 1, "wrong": "recieve", "correct": "receive", "type": "non_word"},
                    {"token_index": 2, "wrong": "teh", "correct": "the", "type": "non_word"}]},
        {"id": "b", "category": "y", "input": s2, "expected": s2, "errors": []}]}
    path = tmp_path / "d.json"
    path.write_text(json.dumps(data), encoding="utf8")
    eng = ScriptedEngine({(s1, "recieve"): ("receive", "corrected"),     # TP, correct top-1
                          (s1, "book"): ("boo", "uncertain"),            # FP (flag only)
                          (s2, "Good"): ("God", "corrected")})           # FP + modified valid token
    o = evaluate(str(path), eng)["overall"]
    assert (o["TP"], o["FP"], o["FN"]) == (1, 2, 1)
    assert abs(o["precision"] - 1 / 3) < 1e-9 and abs(o["recall"] - 1 / 2) < 1e-9
    assert abs(o["f1"] - 0.4) < 1e-9
    assert o["correction_accuracy"] == 0.5          # 1 of 2 erroneous tokens got the right top-1
    assert o["false_correction_rate"] == 0.25       # 1 of 4 valid tokens was modified
    assert o["false_flag_rate"] == 0.5              # 2 of 4 valid tokens were flagged
    assert o["sentence_exact_match"] == 0.0


def test_split_filter_and_per_category(tmp_path):
    rows = [{"id": str(k), "category": "c", "split": sp, "input": "ok", "expected": "ok", "errors": []}
            for k, sp in enumerate(["dev", "test", "test"])]
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"sentences": rows}), encoding="utf8")
    res = evaluate(str(path), ScriptedEngine({}), split="test")
    assert res["n_sentences"] == 2 and res["per_category"]["c"]["sentences"] == 2


def test_shipped_datasets_meet_assignment_minimums():
    en = json.load(open("data/english_eval.json", encoding="utf8"))
    hi = json.load(open("data/multi_eval.json", encoding="utf8"))
    assert len(en["sentences"]) >= 30 and len({s["category"] for s in en["sentences"]}) == 6
    assert len(hi["sentences"]) >= 20 and len({s["category"] for s in hi["sentences"]}) == 5
    for s in en["sentences"] + hi["sentences"]:
        assert len(tokenize(s["input"])) == len(tokenize(s["expected"]))
        for e in s["errors"]:
            assert tokenize(s["input"])[e["token_index"]].text == e["wrong"]
