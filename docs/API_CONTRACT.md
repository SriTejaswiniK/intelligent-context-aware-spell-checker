# Spell-checker API contract

The Flask service listens on `http://127.0.0.1:5000` by default. Requests and
responses use JSON. The service has no authentication and is intended for local
assignment use; do not expose it to an untrusted network without adding
authentication and deployment protections.

## `POST /check`

Checks multi-sentence text and returns the selected engine's standard result
shape.

Request:

```json
{
  "text": "I will recieve the package tomorow.",
  "engine": "proposed",
  "multilingual": false
}
```

- `text` is required and must be a string; an empty string is allowed.
- `engine` is optional: `proposed` (default) or `baseline`.
- `multilingual` is an optional boolean, defaulting to `false`. The proposed
  engine applies its Hinglish gates when enabled; the baseline is English-only
  and does not apply multilingual handling.
- The maximum request body is 1 MiB.

Successful response (`200`):

```json
{
  "original_text": "I will recieve the package tomorow.",
  "corrected_text": "I will receive the package tomorrow.",
  "issues": [
    {
      "id": "i2",
      "start": 7,
      "end": 14,
      "original": "recieve",
      "type": "non_word",
      "status": "corrected",
      "suggestion": "receive",
      "confidence": 0.82,
      "candidates": [],
      "explanation": "Example explanation"
    }
  ],
  "meta": {
    "engine": "proposed",
    "scorer": "distilbert-base-uncased",
    "multilingual": false,
    "latency_ms": 20
  }
}
```

The candidate list and scores are produced by the selected engine; values in
this example are illustrative. Issue `start` and `end` are zero-based,
half-open character offsets into `original_text`. `status` may be `corrected`
or `uncertain`. The API does not apply uncertain suggestions to
`corrected_text`.

Errors use a JSON object with an `error` field. Invalid JSON or fields return
`400`; non-JSON content returns `415`; bodies over 1 MiB return `413`; and an
unexpected engine failure returns `500`. The response does not include
exception details.

## `POST /feedback`

Records aggregate user feedback in the current process. Feedback is not
persisted and submitted text is not retained.

```json
{
  "issue_id": "i2",
  "action": "accept",
  "original": "recieve",
  "suggestion": "receive"
}
```

`action` must be `accept`, `reject`, or `custom`. For `custom`, a non-empty
`suggestion` is required. `issue_id`, `original`, and `suggestion` are
optional strings for every other action. A valid request returns `201` with
`{"status":"recorded","action":"accept"}`.

## `GET /metrics`

Returns process-local request counts, issue/status counts, aggregate feedback
counts, and average engine latency. It does not expose input text or retain
individual feedback records. All values reset when the service process stops.
These operational counters are not the assignment's labelled-dataset
precision, recall, F1, correction-accuracy, or false-correction-rate metrics;
those belong in the evaluation script.

## `GET /` and `GET /api`

`GET /` serves the interactive web interface (`templates/index.html` with
`static/js/app.js` and `static/css/style.css`), which calls `/check` and
`/feedback` from the browser. `GET /api` returns the service name and the
endpoint list as JSON.

## Logging and privacy

By default, the terminal receives only the selected engine, input character
count, and issue count. For a local demonstration with non-sensitive sample
text, set `SPELLCHECK_LOG_TEXT=1` before starting the service to print
original and corrected text. That opt-in log masks common email, phone, and
credential patterns, but is not a substitute for avoiding sensitive input.

## Local requests

Linux:

```bash
curl -sS -X POST http://127.0.0.1:5000/check \
  -H 'Content-Type: application/json' \
  -d '{"text":"I will recieve the package.","engine":"baseline"}'

curl -sS http://127.0.0.1:5000/metrics
```

Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:5000/check `
  -ContentType 'application/json' `
  -Body '{"text":"I will recieve the package.","engine":"baseline"}'

Invoke-RestMethod -Uri http://127.0.0.1:5000/metrics
```
