import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import graph


def test_needs_planning_detects_comparison_questions():
    assert graph._needs_planning("Compare les deux approches en detail.")


def test_needs_planning_skips_simple_questions():
    assert not graph._needs_planning("Quelle est la capitale de la France ?")


def test_critic_route_ends_when_valid():
    state = {
        "verification_status": "completed",
        "verification_valid": True,
        "revision_count": 0,
    }
    assert graph.critic_route(state) == "end"


def test_critic_route_requests_revision_when_invalid_and_under_cap():
    state = {
        "verification_status": "completed",
        "verification_valid": False,
        "revision_count": 0,
    }
    assert graph.critic_route(state) == "writer"


def test_critic_route_stops_after_max_revisions():
    state = {
        "verification_status": "completed",
        "verification_valid": False,
        "revision_count": graph.MAX_REVISIONS,
    }
    assert graph.critic_route(state) == "end"


def test_critic_route_ends_when_verification_did_not_complete():
    state = {"verification_status": "error", "verification_valid": None, "revision_count": 0}
    assert graph.critic_route(state) == "end"


def test_critic_node_retries_with_simpler_prompt_after_failure(monkeypatch):
    # Regression test: a real run against a long multi-section report hit
    # a BadRequestError on the first structured-output attempt. The retry
    # with CRITIC_RETRY_PROMPT must still produce a usable verdict instead
    # of silently giving up on the first failure.
    calls = {"count": 0}

    class FakeResult:
        is_valid = True
        score = 0.9
        issues = []

    def fake_invoke_structured(llm, schema, messages):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("BadRequestError")
        return FakeResult()

    monkeypatch.setattr(graph, "_invoke_structured", fake_invoke_structured)

    state = {
        "question": "Q",
        "draft_report": "R",
        "sources": [{"title": "t", "url": "http://x", "content": "c"}],
    }
    result = graph.critic_node(state)

    assert calls["count"] == 2
    assert result["verification_status"] == "completed"
    assert result["verification_valid"] is True


def test_critic_node_reports_error_after_exhausting_attempts(monkeypatch):
    def always_fail(llm, schema, messages):
        raise RuntimeError("BadRequestError")

    monkeypatch.setattr(graph, "_invoke_structured", always_fail)

    state = {
        "question": "Q",
        "draft_report": "R",
        "sources": [{"title": "t", "url": "http://x", "content": "c"}],
    }
    result = graph.critic_node(state)

    assert result["verification_status"] == "error"
    assert result["verification_valid"] is None
