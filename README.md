# Intelligent Context-Aware Spell Checker

This repository contains the NLP engine, a Flask API and an interactive web
interface for the MTech NLP assignment. The API offers the proposed contextual
engine and a conventional dictionary/edit-distance baseline. The labelled
evaluation datasets are a separate assignment workstream.

## Requirements

- Windows or Linux with Python and its `venv` module and pip. The application
  has been tested with Python 3.9 on Windows and Python 3.12 on Ubuntu WSL.
- `curl` for the Linux API example below.
- A CPU is sufficient. The proposed engine uses DistilBERT on CPU when its
  dependencies and model are available.
- The first proposed-engine run may download `distilbert-base-uncased`. The
  model is then cached by Hugging Face under the current user's cache
  directory. An internet connection is needed for the initial download.

## Setup on Windows or Linux

Use the instructions for your virtual lab's operating system. Create a
separate virtual environment on each system: environments are not portable
between Windows and Linux.

### Windows (PowerShell)

From the repository folder in PowerShell:

```powershell
py -3.9 --version
py -3.9 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the virtual environment's interpreter
directly for each command, for example:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### Linux (shell)

From the repository folder in a Linux terminal, using an unused environment
directory:

```bash
python3 --version
python3 -m venv "$HOME/.venvs/spellchecker"
source "$HOME/.venvs/spellchecker/bin/activate"
python -m pip install --upgrade pip
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
python -m pip install -r requirements.txt
```

Python 3.12 was used for the Ubuntu WSL check. If `venv` or pip is
unavailable, ask the virtual-lab administrator to install the appropriate
Python virtual-environment package (for Ubuntu's system Python, typically
`python3-venv`).

On WSL, keep the Linux virtual environment on the Linux filesystem, as in the
example above, rather than under a Windows-mounted directory. During testing,
PyTorch failed to load from a Windows-mounted environment.

To run a command without activating the environment, use its interpreter
directly:

```bash
"$HOME/.venvs/spellchecker/bin/python" -m pip install -r requirements.txt
```

spaCy/Thinc are optional because they are only used for named-entity
protection. The core app uses capitalization and domain-term safeguards
without them. On either system, with the virtual environment activated, use
the following commands to add NER support:

```text
python -m pip install --only-binary=:all: -r requirements-ner.txt
python -m spacy download en_core_web_sm
```

The binary-only install prevents pip from attempting a local Thinc build. If
no compatible wheel is available for the selected Python/platform, skip this
optional step; the application remains usable with its fallback safeguards.
If DistilBERT is not installed or cannot be loaded, the proposed engine reports
a warning and runs without contextual scoring; real-word contextual
corrections are then not available.

## Run and test

```text
python app.py
```

The service binds to `127.0.0.1:5000`; set `HOST` or `PORT` to override those
values. Debug mode is off by default. On a remote virtual lab, access it from
the lab itself or use the lab's port-forwarding mechanism for port 5000.
The development server has no authentication; do not expose it directly to an
untrusted network. Stop the server with Ctrl+C.

## Web interface

Open `http://127.0.0.1:5000/` in a browser while the server is running. The
API endpoint list is available as JSON at `GET /api`.

1. Enter or paste one or more sentences, or pick an entry from **Sample**.
2. Choose the **Proposed** or **Baseline** engine and, for Hindi-English
   code-mixed text, tick **Hinglish / code-mixed mode**. Click
   **Check spelling** (or press Ctrl+Enter).
3. Flagged words are highlighted: red for non-word errors, orange for
   real-word (context) errors and a dashed underline for uncertain
   suggestions that are not applied automatically.
4. Click a highlighted word to see the explanation, confidence and ranked
   candidates with their edit / phonetic / context / frequency features.
   Accept the suggestion, pick another candidate, reject it to keep the
   original word, or type a custom edit. Each decision is sent to
   `POST /feedback`.
5. The **Original** and **Corrected** panels show the text side by side; the
   corrected text updates with every decision and is also printed to the
   browser console.

Run the tests in a second terminal with the virtual environment activated:

```text
python -m pytest -q
```

## API

The API contract, request examples, error responses, feedback behavior, and
metrics are documented in [docs/API_CONTRACT.md](docs/API_CONTRACT.md).

Quick check on Linux:

```bash
curl -sS -X POST http://127.0.0.1:5000/check \
  -H 'Content-Type: application/json' \
  -d '{"text":"I will recieve the package.","engine":"proposed"}'
```

Quick check on Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:5000/check `
  -ContentType 'application/json' `
  -Body '{"text":"I will recieve the package.","engine":"proposed"}'
```

Choose `"engine":"baseline"` to run the conventional edit-distance system.
To demonstrate original and corrected text in the terminal, use only
non-sensitive sample text and start the app with:

```bash
SPELLCHECK_LOG_TEXT=1 python app.py
```

On Windows PowerShell:

```powershell
$env:SPELLCHECK_LOG_TEXT = "1"
python app.py
```

The default terminal output logs counts, not text.
`GET /metrics` reports process-local operational counters; it is not the
assignment's labelled-dataset evaluation.
