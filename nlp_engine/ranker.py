"""Hybrid lexical + contextual ranking, abstain rule, and ProposedEngine.

    Score(c) = ALPHA * S_edit(w,c) + BETA * S_phon(w,c) + GAMMA * P_ctx(c | sentence) + DELTA * S_freq(c)

* S_edit, S_phon, S_freq come from candidates.py (all in [0,1]).
* P_ctx is the Masked-LM probability of c at the masked position, RE-NORMALISED over the candidate set
  (plus the original word for real-word checks) so it lives in [0,1] like the other features.
* The original word w is scored with the same formula (S_edit = S_phon = 1).

Decision rules
  non-word  : always flagged. status = corrected if best score >= nonword_auto and the winner leads the
              runner-up by >= nonword_margin, otherwise uncertain (shown, not applied).
  real-word : only considered when raw P_MLM(w | context) < tau_real. corrected if
              Score(best) - Score(w) >= delta_min; uncertain if >= delta_uncertain; else w is retained silently.
  protected tokens (NER, acronyms, domain glossary, ...) are never touched.
"""
from __future__ import annotations

import math
import os
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from . import multilingual as ml
from .candidates import _CONFUSION, Candidate, generate_candidates, get_vocab
from .detector import ProtectionGuard, is_non_word, split_sentences, tokenize


@dataclass
class RankerConfig:
    alpha: float = 0.30      # edit similarity
    beta: float = 0.15       # phonetic similarity
    gamma: float = 0.45      # contextual (MLM) probability
    delta: float = 0.10      # unigram frequency
    delta_min: float = 0.20          # real-word auto-correct gap 
    delta_uncertain: float = 0.08    # real-word "please confirm" gap
    tau_real: float = 0.05           # real-word: only suspect words with raw P_MLM below this
    nonword_auto: float = 0.50       # non-word: auto-correct above this score
    nonword_margin: float = 0.03     # non-word: winner must lead runner-up by this much
    nonword_max_edit: int = 2
    realword_max_edit: int = 1
    top_k: int = 5                   # candidates returned to the UI
    context_window: int = 300        # characters of context each side (bounded by sentence)


# --------------------------------------------------------------------------- context scorers
class NullScorer:
    """No contextual model: every candidate gets the same context probability. Used as a fallback and in tests."""
    name = "none"

    def candidate_probs(self, left: str, right: str, words: Sequence[str]) -> Dict[str, float]:
        return {w: 1.0 for w in words}


class DistilBertScorer:
    """Masked-LM probabilities from distilbert-base-uncased (CPU friendly).

    A candidate that is k word-pieces long (e.g. they're -> they ' re) is scored with k [MASK] tokens;
    its probability is the geometric mean of the k per-piece probabilities (approximation).
    """
    name = "distilbert-base-uncased"

    def __init__(self, model_name: str = "distilbert-base-uncased"):
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer
        self._torch = torch
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForMaskedLM.from_pretrained(model_name).eval()
        self.mask = self.tok.mask_token
        self.mask_id = self.tok.mask_token_id

    def candidate_probs(self, left: str, right: str, words: Sequence[str]) -> Dict[str, float]:
        torch = self._torch
        groups: Dict[int, list] = defaultdict(list)
        out: Dict[str, float] = {}
        for w in words:
            pieces = self.tok.tokenize(w)
            ids = self.tok.convert_tokens_to_ids(pieces)
            if not ids or self.tok.unk_token_id in ids:
                out[w] = 1e-9
            else:
                groups[len(ids)].append((w, ids))
        for k, items in groups.items():
            masked = f"{left}{' '.join([self.mask] * k)}{right}"
            enc = self.tok(masked, return_tensors="pt", truncation=True, max_length=256)
            pos = (enc["input_ids"][0] == self.mask_id).nonzero().flatten()
            if len(pos) != k:          # mask got truncated away
                for w, _ in items:
                    out[w] = 1e-9
                continue
            with torch.no_grad():
                logp = torch.log_softmax(self.model(**enc).logits[0, pos], dim=-1)   # (k, vocab)
            for w, ids in items:
                lp = sum(float(logp[j, ids[j]]) for j in range(k)) / k
                out[w] = math.exp(lp)
        return out


def default_scorer():
    try:
        return DistilBertScorer()
    except Exception as e:   # transformers/torch missing or model not cached
        print(f"[ranker] WARNING: DistilBERT unavailable ({e}); running WITHOUT context scoring.", flush=True)
        return NullScorer()


# --------------------------------------------------------------------------- helpers
def match_case(original: str, suggestion: str) -> str:
    if len(original) > 1 and original.isupper():
        return suggestion.upper()
    if original[:1].isupper():
        return suggestion[:1].upper() + suggestion[1:]
    return suggestion


def score_candidates(w: str, w_in_vocab: bool, cands: List[Candidate], probs: Dict[str, float],
                     cfg: RankerConfig) -> Dict[str, dict]:
    """Return {word: {score, edit, phon, context, freq}} for the candidates (and for w if w_in_vocab)."""
    v = get_vocab()
    names = [c.word for c in cands] + ([w] if w_in_vocab else [])
    total = sum(probs.get(n, 1e-9) for n in names) or 1.0
    res: Dict[str, dict] = {}
    for c in cands:
        pc = probs.get(c.word, 1e-9) / total
        res[c.word] = dict(edit=c.s_edit, phon=c.s_phon, context=pc, freq=c.s_freq,
                           score=cfg.alpha * c.s_edit + cfg.beta * c.s_phon + cfg.gamma * pc + cfg.delta * c.s_freq,
                           dist=c.edit_dist)
    if w_in_vocab:
        pw = probs.get(w, 1e-9) / total
        res[w] = dict(edit=1.0, phon=1.0, context=pw, freq=v.freq_score(w),
                      score=cfg.alpha + cfg.beta + cfg.gamma * pw + cfg.delta * v.freq_score(w), dist=0)
    return res


# --------------------------------------------------------------------------- engine
class ProposedEngine:
    def __init__(self, scorer=None, config: Optional[RankerConfig] = None, guard: Optional[ProtectionGuard] = None):
        self.cfg = config or RankerConfig()
        self.scorer = scorer if scorer is not None else default_scorer()
        self.guard = guard or ProtectionGuard()
        get_vocab()   # build indexes once at start-up

    def check(self, text: str, multilingual: bool = False) -> dict:
        t0 = time.time()
        cfg, v = self.cfg, get_vocab()
        tokens = tokenize(text)
        protected = self.guard.protected(text, tokens)
        sents = split_sentences(text)

        # sentence membership
        sent_tokens: List[list] = [[] for _ in sents]
        sent_of: Dict[int, int] = {}
        for tok in tokens:
            for si, (a, b) in enumerate(sents):
                if a <= tok.start < b or (si == len(sents) - 1 and tok.start >= a):
                    sent_tokens[si].append(tok)
                    sent_of[tok.index] = si
                    break

        issues = []
        for tok in tokens:
            if tok.index in protected:
                continue
            si = sent_of.get(tok.index, 0)
            sent_words = [t.text for t in sent_tokens[si]]
            lw = tok.text.replace("’", "'").lower()

            if multilingual:
                gate = ml.decide_before_ranking(tok.text, sent_words)
                if gate.bypass:
                    continue

            non_word = is_non_word(tok.text)
            if not non_word and len(lw) <= 2 and lw not in _CONFUSION:
                continue   # skip very short valid words (huge neighbourhoods, rarely the real error)

            cands = generate_candidates(
                lw,
                max_edit=cfg.nonword_max_edit if non_word else cfg.realword_max_edit,
                use_confusion=not non_word
            )

            # In code-mixed sentences, prioritise candidates with
            # the smallest spelling edit distance. This prevents the
            # English MLM from selecting unrelated words based on context.
            if multilingual and non_word and ml.is_code_mixed(sent_words) and cands:
                min_dist = min(c.edit_dist for c in cands)
                cands = [c for c in cands if c.edit_dist == min_dist]

            if not cands:
                if non_word:
                    issues.append(self._issue(tok, "non_word", "uncertain", None, 0.0, [],
                                              "Non-word with no close dictionary candidate - please check the spelling."))
                continue

            a, b = sents[si]
            left = text[max(a, tok.start - cfg.context_window):tok.start]
            right = text[tok.end:min(b if b > tok.end else len(text), tok.end + cfg.context_window)]
            names = ([lw] if not non_word else []) + [c.word for c in cands]
            probs = self.scorer.candidate_probs(left, right, names)
            scored = score_candidates(lw, not non_word, cands, probs, cfg)
            ranked = sorted((c.word for c in cands), key=lambda x: -scored[x]["score"])
            best = ranked[0]
            bs = scored[best]
            cand_payload = [dict(word=match_case(tok.text, x), score=round(scored[x]["score"], 4),
                                 features={k: round(scored[x][k], 4) for k in ("edit", "phon", "context", "freq")})
                            for x in ranked[:cfg.top_k]]
            ctx = self._ctx_snippet(sent_tokens[si], tok)
            has_ctx = self.scorer.name != "none"

            if non_word:
                if multilingual and ml.low_english_fit(sent_words, bs["dist"], len(lw)).bypass:
                    continue
                margin = bs["score"] - (scored[ranked[1]]["score"] if len(ranked) > 1 else 0.0)
                status = "corrected" if (bs["score"] >= cfg.nonword_auto and margin >= cfg.nonword_margin) else "uncertain"
                expl = (f"Non-word typo (edit distance: {bs['dist']}"
                        f"{', phonetic match' if bs['phon'] >= 0.99 else ''}).")
                expl += (f" Fits context '{ctx}' with {bs['context']:.0%} contextual confidence."
                         if has_ctx else " (no contextual model loaded)")
                if status == "uncertain":
                    expl += " Low confidence - please confirm."
                issues.append(self._issue(tok, "non_word", status, match_case(tok.text, best), bs["score"], cand_payload, expl))
            else:
                p_w = probs.get(lw, 1e-9)
                if not has_ctx or p_w >= cfg.tau_real:
                    continue   # context is satisfied (or unavailable): retain
                gap = bs["score"] - scored[lw]["score"]
                if gap < cfg.delta_uncertain:
                    continue   # abstain: keep the original word
                status = "corrected" if gap >= cfg.delta_min else "uncertain"
                expl = (f"Valid word, but low contextual fit (P={p_w:.2f}). "
                        f"'{match_case(tok.text, best)}' is expected here (P={probs.get(best, 0):.2f}).")
                if status == "uncertain":
                    expl += " Low confidence - please confirm."
                issues.append(self._issue(tok, "real_word", status, match_case(tok.text, best), bs["score"], cand_payload, expl))

        corrected = text
        for it in sorted((i for i in issues if i["status"] == "corrected"), key=lambda i: -i["start"]):
            corrected = corrected[:it["start"]] + it["suggestion"] + corrected[it["end"]:]
        return {"original_text": text, "corrected_text": corrected, "issues": issues,
                "meta": {"engine": "proposed", "scorer": self.scorer.name, "multilingual": multilingual,
                         "latency_ms": int((time.time() - t0) * 1000)}}

    # ------------------------------------------------------------------
    @staticmethod
    def _issue(tok, typ, status, suggestion, conf, cands, expl):
        return {"id": f"i{tok.index}", "start": tok.start, "end": tok.end, "original": tok.text,
                "type": typ, "status": status, "suggestion": suggestion,
                "confidence": round(max(0.0, min(1.0, conf)), 4), "candidates": cands, "explanation": expl}

    @staticmethod
    def _ctx_snippet(sent_toks, tok) -> str:
        i = next((k for k, t in enumerate(sent_toks) if t.index == tok.index), 0)
        prev = sent_toks[i - 1].text if i > 0 else ""
        nxt = sent_toks[i + 1].text if i + 1 < len(sent_toks) else ""
        return f"{prev} ___ {nxt}".strip()
