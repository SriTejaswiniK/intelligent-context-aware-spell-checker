from app import create_app


class FakeEngine:
    def check(self, text, multilingual=False):
        return {
            "original_text": text,
            "corrected_text": text.replace("teh", "the"),
            "issues": [
                {
                    "type": "non_word",
                    "status": "corrected",
                }
            ]
            if "teh" in text
            else [],
            "meta": {
                "engine": "proposed",
                "multilingual": multilingual,
            },
        }


def test_check_validates_payload_and_returns_engine_result():
    app = create_app(lambda _name: FakeEngine())
    app.config["TESTING"] = True
    client = app.test_client()

    response = client.post(
        "/check",
        json={"text": "teh result", "engine": "proposed", "multilingual": True},
    )

    assert response.status_code == 200
    assert response.get_json()["corrected_text"] == "the result"
    assert response.get_json()["meta"]["multilingual"] is True
    assert client.post("/check", json={"text": 12}).status_code == 400
    assert client.post("/check", json={"text": "x", "engine": []}).status_code == 400
    assert client.post(
        "/check", data="{", content_type="application/json"
    ).status_code == 400
    assert client.post("/check", data="text=hello").status_code == 415


def test_check_caches_engine_and_logs_only_redacted_text_when_enabled(caplog):
    created = []
    app = create_app(lambda name: created.append(name) or FakeEngine())
    app.config["TESTING"] = True
    app.config["LOG_TEXT"] = True
    client = app.test_client()

    response = client.post(
        "/check",
        json={"text": "Email me at alice@example.com; phone +1 (555) 123-4567."},
    )
    client.post("/check", json={"text": "another sentence"})

    assert response.status_code == 200
    assert created == ["proposed"]
    assert "alice@example.com" not in caplog.text
    assert "[EMAIL]" in caplog.text
    assert "[PHONE]" in caplog.text


def test_feedback_and_metrics_are_aggregate_only():
    app = create_app(lambda _name: FakeEngine())
    app.config["TESTING"] = True
    client = app.test_client()

    checked = client.post("/check", json={"text": "teh word"})
    assert checked.status_code == 200
    feedback = client.post(
        "/feedback",
        json={
            "issue_id": "i0",
            "action": "custom",
            "original": "teh",
            "suggestion": "the",
        },
    )
    assert feedback.status_code == 201
    assert client.post(
        "/feedback", json={"action": "custom", "suggestion": " "}
    ).status_code == 400

    metrics = client.get("/metrics").get_json()
    assert metrics["checks"] == 1
    assert metrics["engine_requests"]["proposed"] == 1
    assert metrics["feedback"]["custom"] == 1
    assert metrics["issue_types"]["non_word"] == 1
    assert "teh" not in str(metrics)


def test_home_and_health_endpoints():
    app = create_app(lambda _name: FakeEngine())
    client = app.test_client()

    home = client.get("/")
    assert home.status_code == 200
    assert home.mimetype == "text/html"
    assert b'id="check-btn"' in home.data
    assert client.get("/api").get_json()["endpoints"]["check"] == "POST /check"
    assert client.get("/health").get_json() == {"status": "ok"}


def test_check_routes_to_the_real_edit_distance_baseline():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    response = client.post(
        "/check",
        json={"text": "I will recieve the package.", "engine": "baseline"},
    )

    assert response.status_code == 200
    assert response.get_json()["corrected_text"] == "I will receive the package."
    assert response.get_json()["meta"]["engine"] == "baseline"
