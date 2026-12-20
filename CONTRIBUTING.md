# Contributing to the Intelligent Context-Aware Spell Checker

**BITS WILP · NLP Applications · Assignment 1 · 10 marks**

This group project builds a Flask-based spell checker that detects non-word
and contextual real-word errors, ranks correction candidates, and lets users
review suggestions. It also investigates how the English system behaves on
Hindi and English-Hindi code-mixed text.

The assignment consists of **Task A: design, implementation, and evaluation
(8 marks)** and **Task B: multilingual investigation and design (2 marks)**.
See the assignment problem statement for the authoritative requirements.

[Setup and run](README.md) · [API contract](docs/API_CONTRACT.md) ·
[Team and responsibilities](#team-and-responsibilities) ·
[Integration and handoff](#integration-and-handoff) ·
[Submission checklist](#submission-checklist)

## Team and responsibilities

Replace the placeholders with the actual team details before submission.
The approximately equal work split below is a team planning guide, not an
official mark allocation.

| Member | Name | Registration number | Role |
|---|---|---|---|
| 1 | TBD | TBD | Core NLP and ranking architect |
| 2 | Kadiwala Vishal Bhikhubhai | 2025AA05392 | Backend, virtual lab, and integration lead |
| 3 | Kadu Prasad Pralhad | 2025AA05195 | Frontend and interactive UX developer |
| 4 | TBD | TBD | Evaluation, multilingual research, and report lead |

### Member 1: Core NLP and ranking

- Implement non-word and potential real-word detection, including protection
  for proper nouns, abbreviations, and domain terms.
- Generate candidates using edit distance and phonetic similarity; handle
  insertion, deletion, substitution, and transposition errors.
- Rank candidates using lexical similarity and context. Explain the ranking
  features, weights, and decision thresholds.
- Retain the original word when evidence is insufficient, and implement the
  lightweight multilingual enhancement for the Task B comparison.
- Maintain focused tests and communicate the engine result format to the
  backend and evaluation owners.

Main files: [nlp_engine/](nlp_engine/), especially
[candidates.py](nlp_engine/candidates.py), [detector.py](nlp_engine/detector.py),
[ranker.py](nlp_engine/ranker.py), and
[multilingual.py](nlp_engine/multilingual.py); also
[domain_terms.txt](data/domain_terms.txt) and
[hinglish_vocab.txt](data/hinglish_vocab.txt).

### Member 2: Backend, virtual lab, and integration

- Maintain the Flask service, its `/check`, `/feedback`, and `/metrics`
  endpoints, input validation, and terminal output for local demonstrations.
- Maintain the dictionary/edit-distance baseline for comparison with the
  proposed engine.
- Keep dependency configuration and Windows and Linux virtual-lab setup
  instructions reproducible.
- Agree on the API contract with Member 3 and integrate the engine, backend,
  and frontend. Test the complete flow in the virtual lab.

Main files: [app.py](app.py), [baseline.py](nlp_engine/baseline.py),
[requirements.txt](requirements.txt), [requirements-ner.txt](requirements-ner.txt),
[README.md](README.md), [API_CONTRACT.md](docs/API_CONTRACT.md), and
[test_contract.py](tests/test_contract.py).

### Member 3: Frontend and interactive UX

- Build a responsive HTML, CSS, and JavaScript interface accepting
  multi-sentence input.
- Highlight potential non-word and real-word errors and show ranked
  alternatives, confidence scores, and understandable explanations.
- Let users accept, reject, or choose an alternative or custom correction.
- Show original and corrected text, integrate with Member 2's API, and
  capture screenshots of successful corrections and failure cases.

Main files: [index.html](templates/index.html), [app.js](static/js/app.js),
[style.css](static/css/style.css), and the
[screenshots folder](report/screenshots/).

### Member 4: Evaluation, multilingual research, and report

- Create an English dataset with at least 30 labelled sentences covering
  non-word errors, real-word errors, multiple errors, proper nouns/domain
  terms, ambiguous candidates, and correct controls.
- Create a Hindi and English-Hindi dataset with at least 20 labelled
  sentences covering the five categories in the assignment.
- Compare the proposed and baseline systems using detection precision,
  recall and F1, correction accuracy, and false correction rate. Define
  each metric and analyse at least three failure cases.
- Run the original English system on the multilingual dataset, classify its
  failures, and compare it with the lightweight enhancement on the same
  dataset. Check for additional errors and effects on English.
- Practically test two existing multilingual writing-assistance products on
  a common subset. Record outputs, limitations, and untestable features.
- Compare at least two multilingual design approaches, justify the
  recommendation, and assemble the technical report and workflow diagram.

Main files: [english_eval.json](data/english_eval.json),
[multi_eval.json](data/multi_eval.json), [evaluate.py](evaluate.py), and
the [report folder](report/).

## Integration and handoff

1. Follow [README.md](README.md) for environment setup, startup, and tests.
   The frontend and labelled evaluation data are separate workstreams; their
   presence should be checked before claiming a complete application.
2. Before changing the engine or API response, coordinate with the affected
   members and update [API_CONTRACT.md](docs/API_CONTRACT.md). Preserve
   issue offsets against the original text so the frontend can highlight
   the correct words.
3. Keep changes focused on your workstream. Add or update tests for behavior
   you introduce or fix. Record commands run, actual outcomes, and known
   limitations for the team.
4. When a shared Git repository is available, coordinate changes through
   feature branches and reviews. Include the relevant files, test results,
   and any integration dependencies in the handoff.
5. Before submission, run the integrated application and tests in the
   virtual lab. Check both terminal and browser output and capture evidence
   from the version being submitted.

## Submission checklist

- [ ] Python and frontend source code, dependencies, and reproducible virtual-lab
  instructions.
- [ ] English and multilingual labelled datasets with inputs, expected
  corrections, and error categories.
- [ ] Baseline-versus-proposed metrics, metric definitions, and at least three
  explained English failure cases.
- [ ] Multilingual baseline and enhancement results, failure taxonomy, and
  assessment of any English regressions.
- [ ] Technical report with ranking rationale, design decisions, comparison
  of two multilingual approaches, and a workflow diagram.
- [ ] Practical comparison of two existing products using the same
  multilingual examples, including anything that could not be tested.
- [ ] Screenshots of the application workflow, successful corrections, and
  failure cases.
- [ ] References for datasets, libraries, models, and other resources.
- [ ] Four member names, registration numbers, and contributions checked
  against the final submitted work.
