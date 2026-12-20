"""Flask API for the context-aware spell checker."""
from __future__ import annotations

import logging
import os
import re
import threading
import time
from typing import Any, Callable, Dict, Optional, Protocol

from flask import Flask, current_app, jsonify, render_template, request
from werkzeug.exceptions import HTTPException, InternalServerError

from nlp_engine import get_engine


class SpellcheckEngine(Protocol):
    def check(self, text: str, multilingual: bool = False) -> Dict[str, Any]:
        ...


_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{6,}\d(?!\w)")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]+=*", re.IGNORECASE)
_SECRET_RE = re.compile(
    r"\b(password|secret|api[_-]?key|token)\s*[:=]\s*(['\"]?)[^\s,;]+",
    re.IGNORECASE,
)


def _redact_log_text(text: str) -> str:
    """Mask common contact details and credential-shaped values before console logging."""
    safe_text = text.replace("\r", " ").replace("\n", " ")
    safe_text = _BEARER_RE.sub("Bearer [REDACTED]", safe_text)
    safe_text = _SECRET_RE.sub(lambda match: f"{match.group(1)}=[REDACTED]", safe_text)
    safe_text = _EMAIL_RE.sub("[EMAIL]", safe_text)
    return _PHONE_RE.sub("[PHONE]", safe_text)


def _environment_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def create_app(
    engine_factory: Optional[Callable[[str], SpellcheckEngine]] = None,
) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    app.config["LOG_TEXT"] = _environment_flag("SPELLCHECK_LOG_TEXT")
    app.logger.setLevel(logging.INFO)

    make_engine = engine_factory or get_engine
    engines: Dict[str, SpellcheckEngine] = {}
    engine_lock = threading.Lock()
    metrics_lock = threading.Lock()
    metrics: Dict[str, Any] = {
        "checks": 0,
        "engine_requests": {"proposed": 0, "baseline": 0},
        "issue_types": {},
        "issue_statuses": {},
        "feedback": {"accept": 0, "reject": 0, "custom": 0},
        "latency_total_ms": 0.0,
    }

    def get_cached_engine(name: str) -> SpellcheckEngine:
        with engine_lock:
            if name not in engines:
                engines[name] = make_engine(name)
            return engines[name]

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api")
    def api_info():
        return jsonify(
            {
                "service": "intelligent-context-aware-spell-checker",
                "endpoints": {
                    "check": "POST /check",
                    "feedback": "POST /feedback",
                    "metrics": "GET /metrics",
                },
            }
        )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/check")
    def check_text():
        if not request.is_json:
            return jsonify({"error": "content_type_must_be_json"}), 415

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "request_body_must_be_a_json_object"}), 400

        text = payload.get("text")
        if not isinstance(text, str):
            return jsonify({"error": "text_must_be_a_string"}), 400

        engine_name = payload.get("engine", "proposed")
        if not isinstance(engine_name, str) or engine_name not in {
            "proposed",
            "baseline",
        }:
            return jsonify({"error": "engine_must_be_proposed_or_baseline"}), 400

        multilingual = payload.get("multilingual", False)
        if not isinstance(multilingual, bool):
            return jsonify({"error": "multilingual_must_be_a_boolean"}), 400

        started = time.perf_counter()
        engine = get_cached_engine(engine_name)
        result = engine.check(text, multilingual=multilingual)
        elapsed_ms = (time.perf_counter() - started) * 1000

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("corrected_text"), str)
            or not isinstance(result.get("issues"), list)
        ):
            raise RuntimeError("spell-check engine returned an invalid response")

        if app.config["LOG_TEXT"]:
            current_app.logger.info(
                "spellcheck engine=%s original=%s corrected=%s",
                engine_name,
                _redact_log_text(text),
                _redact_log_text(result["corrected_text"]),
            )
        else:
            current_app.logger.info(
                "spellcheck engine=%s characters=%d issues=%d",
                engine_name,
                len(text),
                len(result["issues"]),
            )

        with metrics_lock:
            metrics["checks"] += 1
            metrics["engine_requests"][engine_name] += 1
            metrics["latency_total_ms"] += elapsed_ms
            for issue in result["issues"]:
                issue_type = issue.get("type", "unknown")
                issue_status = issue.get("status", "unknown")
                metrics["issue_types"][issue_type] = (
                    metrics["issue_types"].get(issue_type, 0) + 1
                )
                metrics["issue_statuses"][issue_status] = (
                    metrics["issue_statuses"].get(issue_status, 0) + 1
                )

        return jsonify(result)

    @app.post("/feedback")
    def record_feedback():
        if not request.is_json:
            return jsonify({"error": "content_type_must_be_json"}), 415

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "request_body_must_be_a_json_object"}), 400

        action = payload.get("action")
        if not isinstance(action, str) or action not in {
            "accept",
            "reject",
            "custom",
        }:
            return jsonify({"error": "action_must_be_accept_reject_or_custom"}), 400

        for field in ("issue_id", "original", "suggestion"):
            if field in payload and not isinstance(payload[field], str):
                return jsonify({"error": f"{field}_must_be_a_string"}), 400
        if action == "custom" and not payload.get("suggestion", "").strip():
            return jsonify({"error": "custom_feedback_requires_a_suggestion"}), 400

        with metrics_lock:
            metrics["feedback"][action] += 1

        return jsonify({"status": "recorded", "action": action}), 201

    @app.get("/metrics")
    def get_metrics():
        with metrics_lock:
            checks = metrics["checks"]
            return jsonify(
                {
                    "checks": checks,
                    "engine_requests": dict(metrics["engine_requests"]),
                    "issue_types": dict(metrics["issue_types"]),
                    "issue_statuses": dict(metrics["issue_statuses"]),
                    "feedback": dict(metrics["feedback"]),
                    "average_latency_ms": round(
                        metrics["latency_total_ms"] / checks, 2
                    )
                    if checks
                    else 0.0,
                }
            )

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return jsonify(
            {
                "error": error.name.lower().replace(" ", "_"),
                "message": error.description,
            }
        ), error.code

    @app.errorhandler(InternalServerError)
    def handle_internal_error(error: InternalServerError):
        original = error.original_exception
        if original is not None:
            app.logger.error("Unhandled request error (%s)", type(original).__name__)
        else:
            app.logger.error("Internal server error")
        return jsonify({"error": "internal_server_error"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=_environment_flag("FLASK_DEBUG"),
    )
