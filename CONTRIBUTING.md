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
| 1 | K SRITEJASWINI | 2025AA05146 | Core NLP and ranking architect, Evaluation, multilingual research |
| 2 | Kadiwala Vishal Bhikhubhai | 2025AA05392 | Backend, virtual lab, and integration lead |
| 3 | Kadu Prasad Pralhad | 2025AA05195 | Frontend and interactive UX developer, Report lead |

### Member 1: Core NLP, ranking, evaluation, and multilingual research

- Implement non-word and real-word error detection (protecting proper nouns,
  abbreviations, and domain terms) and candidate generation using edit distance
  and phonetic similarity across all four edit operations.
- Rank candidates with lexical similarity and context; document features,
  weights, decision thresholds, abstention rules, and the Task B multilingual
  enhancement.
- Build and run the English (30+ sentences) and Hindi/Hinglish (20+
  sentences) evaluation datasets, baseline-vs-proposed metrics, and at least
  three failure-case analyses.
- Evaluate the English system and enhancement on multilingual text, check for
  English regressions, compare two existing multilingual products, and justify
  the recommended design approach.
- Maintain focused engine tests and share the result format with Members 2
  and 3.

Main files: [nlp_engine/](nlp_engine/) (`candidates.py`, `detector.py`,
`ranker.py`, `multilingual.py`), [domain_terms.txt](data/domain_terms.txt),
[hinglish_vocab.txt](data/hinglish_vocab.txt),
[english_eval.json](data/english_eval.json),
[multi_eval.json](data/multi_eval.json), and [evaluate.py](evaluate.py).

### Member 2: Backend, virtual lab, and integration

- Maintain the Flask service (`/check`, `/feedback`, `/metrics`), input
  validation, error handling, and terminal output for local demonstrations.
- Maintain the dictionary/edit-distance baseline for comparison with the
  proposed engine and support reproducible metric runs across environments.
- Keep dependency files (`requirements.txt`, `requirements-ner.txt`) and
  Windows/Linux virtual-lab setup instructions accurate and reproducible.
- Coordinate the API contract with Member 3, integrate the engine, backend,
  and frontend, and verify end-to-end flows and contract tests.
- Document runtime constraints, environment parity notes, and integration
  checks for the team handoff.

Main files: [app.py](app.py), [baseline.py](nlp_engine/baseline.py),
[requirements.txt](requirements.txt), [requirements-ner.txt](requirements-ner.txt),
[README.md](README.md), [API_CONTRACT.md](docs/API_CONTRACT.md), and
[test_contract.py](tests/test_contract.py).

### Member 3: Frontend, interactive UX, and report

- Build a responsive HTML, CSS, and JavaScript interface accepting
  multi-sentence input with error highlights, ranked alternatives, confidence
  scores, and explanations.
- Support accept, reject, alternative selection, and custom edits alongside
  original and corrected text views integrated with Member 2's API.
- Capture screenshots of workflows, successful corrections, failure cases,
  and browser/terminal verification evidence for submission.
- Assemble the technical report incorporating Member 1's ranking rationale,
  evaluation metrics, failure taxonomy, product comparison, workflow diagram,
  and references.
- Review final submission completeness, formatting, and member attribution
  against the checklist.

Main files: [index.html](templates/index.html), [app.js](static/js/app.js),
[style.css](static/css/style.css), [screenshots/](report/screenshots/),
and [report/](report/).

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
- [ ] Team member names, registration numbers, and contributions checked
  against the final submitted work.
