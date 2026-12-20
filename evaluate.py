"""Evaluation of the baseline vs the proposed spell checker and the multilingual
before/after experiment.

Metric definitions (TOKEN level; tokens = nlp_engine.detector.tokenize word tokens):
  A token is FLAGGED if the engine returned an issue for it (status corrected OR uncertain).
  A token is MODIFIED if the engine auto-applied a change to it (status == corrected).

  TP_det / FP_det / FN_det : flagged & erroneous / flagged & valid / erroneous & not flagged
  Detection precision      = TP_det / (TP_det + FP_det)
  Detection recall         = TP_det / (TP_det + FN_det)
  Detection F1             = 2PR / (P + R)
  Correction accuracy      = #erroneous tokens whose top-1 suggestion equals the gold word (case-insensitive)
                             / #erroneous tokens                      (missed errors count as wrong)
  False correction rate    = #valid tokens that were MODIFIED / #valid tokens
  False flag rate          = #valid tokens that were FLAGGED (incl. 'uncertain') / #valid tokens  
  Sentence exact match     = fraction of sentences whose corrected_text equals the gold text      

Usage
  python evaluate.py --data data/english_eval.json --engine proposed --split test
  python evaluate.py --data data/multi_eval.json --engine proposed --multilingual on
  python evaluate.py --all                      # full experiment matrix -> report/results.md + report/results.json
Add --no-context to run the proposed engine without DistilBERT (fast; real-word errors then cannot be found).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from typing import Dict, List, Optional

from nlp_engine.detector import tokenize

ROOT = os.path.dirname(os.path.abspath(__file__))
EN_PATH = os.path.join(ROOT, "data", "english_eval.json")
MULTI_PATH = os.path.join(ROOT, "data", "multi_eval.json")
OUT_DIR = os.path.join(ROOT, "report")


# ----------------------------------------------------------------------------- metrics
def _div(a: float, b: float) -> float:
    return a / b if b else 0.0


def empty_counts() -> Dict[str, int]:
    return dict(sentences=0, exact=0, tokens=0, gold=0, tp=0, fp=0, fn=0, valid=0,
                top1=0, applied_right=0, modified_valid=0)


def finalize(c: Dict[str, int]) -> Dict[str, float]:
    p, r = _div(c["tp"], c["tp"] + c["fp"]), _div(c["tp"], c["tp"] + c["fn"])
    return {
        "sentences": c["sentences"], "gold_errors": c["gold"], "valid_tokens": c["valid"],
        "TP": c["tp"], "FP": c["fp"], "FN": c["fn"],
        "precision": p, "recall": r, "f1": _div(2 * p * r, p + r),
        "correction_accuracy": _div(c["top1"], c["gold"]),
        "false_correction_rate": _div(c["modified_valid"], c["valid"]),
        "false_flag_rate": _div(c["fp"], c["valid"]),
        "sentence_exact_match": _div(c["exact"], c["sentences"]),
    }


def score_sentence(row: dict, result: dict, counts: Dict[str, int], failures: List[dict]) -> None:
    text = row["input"]
    tokens = tokenize(text)
    by_start = {t.start: t for t in tokens}
    gold = {e["token_index"]: e for e in row["errors"]}
    issues = {}
    for it in result["issues"]:
        t = by_start.get(it["start"])
        if t is not None:
            issues[t.index] = it

    counts["sentences"] += 1
    counts["exact"] += int(result["corrected_text"] == row["expected"])
    counts["tokens"] += len(tokens)
    for t in tokens:
        g, it = gold.get(t.index), issues.get(t.index)
        flagged, applied = it is not None, it is not None and it["status"] == "corrected"
        sugg = (it.get("suggestion") or "").lower() if it else ""
        if g:
            counts["gold"] += 1
            if flagged:
                counts["tp"] += 1
                if sugg == g["correct"].lower():
                    counts["top1"] += 1
                    counts["applied_right"] += int(applied)
                else:
                    failures.append(_failure("WRONG_SUGGESTION", row, t, g, it))
            else:
                counts["fn"] += 1
                failures.append(_failure("MISSED_ERROR", row, t, g, None))
        else:
            counts["valid"] += 1
            if flagged:
                counts["fp"] += 1
                if applied:
                    counts["modified_valid"] += 1
                failures.append(_failure("FALSE_CORRECTION" if applied else "FALSE_FLAG", row, t, None, it))


# ----------------------------------------------------------------------------- failure analysis helpers
def _script_nonlatin(word: str) -> bool:
    from nlp_engine.multilingual import script_of
    return script_of(word) not in ("LATIN", "OTHER")


def suggest_root_cause(kind: str, row: dict, tok, gold: Optional[dict], issue: Optional[dict]) -> List[str]:
    """HEURISTIC pre-tagging with the six Task-B taxonomy labels."""
    from nlp_engine.multilingual import is_romanized_hindi
    labels: List[str] = []
    text = row["input"]
    before = text[tok.start - 1] if tok.start > 0 else " "
    after = text[tok.end] if tok.end < len(text) else " "
    if before in "-_/" or after in "-_/":
        labels.append("Tokenization")
    if _script_nonlatin(tok.text):
        labels += ["Language Identification (LID)", "Vocabulary Limitations"]
    elif kind in ("FALSE_FLAG", "FALSE_CORRECTION") and is_romanized_hindi(tok.text):
        labels += ["Language Identification (LID)", "Vocabulary Limitations"]
    elif kind in ("FALSE_FLAG", "FALSE_CORRECTION") and row.get("category") in ("transliterated", "code_mixed", "ambiguous_cross_lingual"):
        labels += ["Language Identification (LID)", "Vocabulary Limitations"]
    elif kind == "FALSE_FLAG" or kind == "FALSE_CORRECTION":
        labels.append("Vocabulary Limitations")
    elif kind == "MISSED_ERROR":
        labels.append("Contextual Representation" if gold and gold.get("type") == "real_word" else "Vocabulary Limitations")
    elif kind == "WRONG_SUGGESTION" and issue:
        cands = [c["word"].lower() for c in issue.get("candidates", [])]
        labels.append("Candidate Ranking" if gold and gold["correct"].lower() in cands else "Candidate Generation")
    return labels or ["(unclassified)"]


def _failure(kind, row, tok, gold, issue) -> dict:
    return {"kind": kind, "id": row["id"], "category": row["category"], "input": row["input"],
            "token": tok.text, "gold": gold["correct"] if gold else None,
            "suggestion": issue.get("suggestion") if issue else None,
            "status": issue.get("status") if issue else None,
            "top_candidates": [c["word"] for c in issue.get("candidates", [])[:3]] if issue else [],
            "explanation": issue.get("explanation") if issue else None,
            "suggested_root_cause": suggest_root_cause(kind, row, tok, gold, issue)}


# ----------------------------------------------------------------------------- running
def build_engine(name: str, no_context: bool):
    if name == "baseline":
        from nlp_engine.baseline import BaselineEngine
        return BaselineEngine()
    from nlp_engine.ranker import NullScorer, ProposedEngine
    return ProposedEngine(scorer=NullScorer() if no_context else None)


def evaluate(data_path: str, engine, multilingual: bool = False, split: str = "all") -> dict:
    with open(data_path, encoding="utf8") as f:
        data = json.load(f)
    rows = [r for r in data["sentences"] if split == "all" or r.get("split") == split]
    overall, per_cat, failures = empty_counts(), defaultdict(empty_counts), []
    for row in rows:
        result = engine.check(row["input"], multilingual=multilingual)
        fl: List[dict] = []
        score_sentence(row, result, overall, fl)
        c = empty_counts()
        score_sentence(row, result, c, [])
        for k, v in c.items():
            per_cat[row["category"]][k] += v
        failures += fl
    return {"overall": finalize(overall), "per_category": {k: finalize(v) for k, v in per_cat.items()},
            "failures": failures, "scorer": getattr(getattr(engine, "scorer", None), "name", "n/a"),
            "n_sentences": len(rows), "split": split}


# ----------------------------------------------------------------------------- reporting
METRIC_COLS = [("precision", "Precision"), ("recall", "Recall"), ("f1", "F1"),
               ("correction_accuracy", "Corr. acc."), ("false_correction_rate", "FCR"),
               ("false_flag_rate", "False-flag rate"), ("sentence_exact_match", "Sentence exact")]


def md_table(rows: Dict[str, dict]) -> str:
    head = "| System | " + " | ".join(n for _, n in METRIC_COLS) + " | TP/FP/FN |\n"
    head += "|---|" + "---|" * (len(METRIC_COLS) + 1) + "\n"
    body = ""
    for name, res in rows.items():
        o = res["overall"]
        body += f"| {name} | " + " | ".join(f"{o[k]:.3f}" for k, _ in METRIC_COLS) + f" | {o['TP']}/{o['FP']}/{o['FN']} |\n"
    return head + body


def md_by_category(res: dict) -> str:
    head = "| Category | Sent. | Gold err. | P | R | F1 | Corr. acc. | FCR |\n|---|---|---|---|---|---|---|---|\n"
    body = ""
    for cat, o in res["per_category"].items():
        body += (f"| {cat} | {o['sentences']} | {o['gold_errors']} | {o['precision']:.2f} | {o['recall']:.2f} | "
                 f"{o['f1']:.2f} | {o['correction_accuracy']:.2f} | {o['false_correction_rate']:.2f} |\n")
    return head + body


def print_summary(title: str, res: dict, show_failures: int = 0) -> None:
    o = res["overall"]
    print(f"\n=== {title}  [{res['n_sentences']} sentences, split={res['split']}, scorer={res['scorer']}]")
    print("  " + "  ".join(f"{n}={o[k]:.3f}" for k, n in METRIC_COLS) + f"  TP/FP/FN={o['TP']}/{o['FP']}/{o['FN']}")
    for f in res["failures"][:show_failures]:
        print(f"  - {f['kind']:<16} {f['id']} '{f['token']}' gold={f['gold']} got={f['suggestion']} "
              f"({f['status']}) -> {', '.join(f['suggested_root_cause'])}")


def run_all(no_context: bool, split: str) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    base, prop = build_engine("baseline", no_context), build_engine("proposed", no_context)
    runs = {
        "english": {"Baseline (dictionary + edit distance)": evaluate(EN_PATH, base, False, split),
                    "Proposed (hybrid contextual)": evaluate(EN_PATH, prop, False, split),
                    "Proposed + multilingual gate": evaluate(EN_PATH, prop, True, split)},
        "multilingual": {"Baseline": evaluate(MULTI_PATH, base, False, split),
                         "Task-A engine, no enhancement (before)": evaluate(MULTI_PATH, prop, False, split),
                         "Task-A engine + Hinglish gate (after)": evaluate(MULTI_PATH, prop, True, split)},
    }
    scorer = runs["english"]["Proposed (hybrid contextual)"]["scorer"]
    md = [f"# Evaluation results\n\nSplit: `{split}`. Context scorer for the proposed engine: `{scorer}`.\n"]
    if scorer == "none":
        md.append("> **Context model not used** (`--no-context` or DistilBERT unavailable): real-word errors cannot be "
                  "detected in these numbers. Re-run on a machine with DistilBERT for the final report.\n")
    md.append("## English dataset (Task A.4)\n\n" + md_table(runs["english"]))
    md.append("\n### Per-category (proposed)\n\n" + md_by_category(runs["english"]["Proposed (hybrid contextual)"]))
    md.append("\n### English regression check\n\nThe multilingual gate must not hurt English: compare the 2nd and 3rd rows above "
              "(identical rows = zero regression).\n")
    md.append("\n## Multilingual dataset (Task B.1)\n\n" + md_table(runs["multilingual"]))
    md.append("\n### Per-category (before enhancement)\n\n"
              + md_by_category(runs["multilingual"]["Task-A engine, no enhancement (before)"]))
    md.append("\n### Per-category (after enhancement)\n\n"
              + md_by_category(runs["multilingual"]["Task-A engine + Hinglish gate (after)"]))
    md.append("\n## Failure cases (auto-tagged; review the root-cause labels by hand)\n")
    for title, res in (("English - proposed", runs["english"]["Proposed (hybrid contextual)"]),
                       ("Multilingual - before enhancement", runs["multilingual"]["Task-A engine, no enhancement (before)"]),
                       ("Multilingual - after enhancement", runs["multilingual"]["Task-A engine + Hinglish gate (after)"])):
        md.append(f"\n### {title}\n\n| Kind | ID | Input | Token | Gold | Got (status) | Suggested root cause |\n|---|---|---|---|---|---|---|\n")
        for f in res["failures"]:
            md.append(f"| {f['kind']} | {f['id']} | {f['input']} | `{f['token']}` | {f['gold'] or ''} | "
                      f"{f['suggestion'] or ''} ({f['status'] or '-'}) | {', '.join(f['suggested_root_cause'])} |\n")
    with open(os.path.join(OUT_DIR, "results.md"), "w", encoding="utf8") as f:
        f.write("".join(md))
    with open(os.path.join(OUT_DIR, "results.json"), "w", encoding="utf8") as f:
        json.dump(runs, f, ensure_ascii=False, indent=2)
    for ds, rs in runs.items():
        for name, res in rs.items():
            print_summary(f"{ds}: {name}", res)
    print(f"\nWrote {os.path.join('report', 'results.md')} and report/results.json")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="path to an evaluation JSON file")
    ap.add_argument("--engine", default="proposed", choices=["proposed", "baseline"])
    ap.add_argument("--multilingual", default="off", choices=["on", "off"])
    ap.add_argument("--split", default="all", choices=["all", "dev", "test"])
    ap.add_argument("--no-context", action="store_true", help="proposed engine without DistilBERT")
    ap.add_argument("--show-failures", type=int, default=10)
    ap.add_argument("--all", action="store_true", help="run the full experiment matrix and write report/results.*")
    ap.add_argument("--out", help="optional path to dump this run's JSON")
    args = ap.parse_args()
    if args.all:
        run_all(args.no_context, args.split)
        return
    if not args.data:
        ap.error("--data is required unless --all is given")
    res = evaluate(args.data, build_engine(args.engine, args.no_context), args.multilingual == "on", args.split)
    print_summary(f"{args.engine} (multilingual={args.multilingual}) on {os.path.basename(args.data)}", res, args.show_failures)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.exit(main())
