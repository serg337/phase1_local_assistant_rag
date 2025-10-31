from __future__ import annotations

from fastapi.testclient import TestClient

from app import server


def test_homepage_serves_html():
    with TestClient(server.app) as client:
        resp = client.get("/")
        assert resp.status_code == 200
        assert "Local Assistant" in resp.text


def test_health_endpoint():
    with TestClient(server.app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


def test_ask_endpoint_monkeypatched(monkeypatch):
    with TestClient(server.app) as client:
        def fake_answer_query(question, cfg, store, debug=False):
            return {
                "answer": {"answer": "ownership", "citations": [], "confidence": "medium", "abstained": False},
                "retrieval": {"selected": 1, "avg_sim": 0.8},
                "guardrails": {"triggered": False},
            }

        monkeypatch.setattr(server, "answer_query", fake_answer_query)

        resp = client.post("/ask", json={"question": "test", "rewrite": False})
        assert resp.status_code == 200
        body = resp.json()
        assert body["answer"]["answer"] == "ownership"
        assert body["guardrails"]["triggered"] is False
        assert isinstance(body.get("timings"), dict)


def test_ingest_endpoint(monkeypatch):
    with TestClient(server.app) as client:
        def fake_ingest(cfg):
            return (2, 10)

        monkeypatch.setattr(server, "run_ingest", fake_ingest)
        resp = client.post("/ingest")
        assert resp.status_code == 200
        assert resp.json() == {"files": 2, "chunks": 10}
