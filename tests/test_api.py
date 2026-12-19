import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi.testclient import TestClient

import api


client = TestClient(api.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_rejects_empty_question():
    response = client.post("/ask", json={"question": "   "})
    assert response.status_code == 400


def test_ask_rejects_oversized_question():
    # Nothing used to cap the size of a single request body - an
    # arbitrarily long question was forwarded as-is into every Groq/Tavily
    # call with no limit.
    oversized = "a" * (api.MAX_QUESTION_LENGTH + 1)
    response = client.post("/ask", json={"question": oversized})
    assert response.status_code == 422


def test_ask_accepts_question_at_the_length_limit(monkeypatch):
    monkeypatch.setattr(api.graph, "invoke", lambda state, config=None: {"ok": True})
    at_limit = "a" * api.MAX_QUESTION_LENGTH
    response = client.post("/ask", json={"question": at_limit})
    assert response.status_code == 200


def test_ask_returns_graph_result(monkeypatch):
    # The HTTP layer should be testable without ever calling Groq/Tavily;
    # graph.invoke is the one call that would otherwise require real keys.
    fake_result = {"final_report": "rapport de test", "verification_valid": True}
    monkeypatch.setattr(api.graph, "invoke", lambda state, config=None: fake_result)

    response = client.post("/ask", json={"question": "Une question ?"})

    assert response.status_code == 200
    assert response.json() == fake_result


def test_ask_translates_unexpected_error_to_502(monkeypatch):
    def raise_runtime_error(state, config=None):
        raise RuntimeError("Groq indisponible")

    monkeypatch.setattr(api.graph, "invoke", raise_runtime_error)
    response = client.post("/ask", json={"question": "Une question ?"})
    assert response.status_code == 502
