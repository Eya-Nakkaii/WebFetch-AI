import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import graph


def test_invoke_structured_uses_json_schema_mode(monkeypatch):
    # Regression test: ChatGroq.with_structured_output() defaults to
    # method="function_calling" (forced tool-calling). A real run against
    # a long verification prompt failed with "Tool choice is required, but
    # model did not call a tool" under that default - the model answered
    # in plain text instead of invoking the tool. method="json_schema"
    # (Groq's native structured-output mode) did not reproduce it.
    captured = {}

    class FakeStructuredRunnable:
        def invoke(self, messages):
            return "ok"

    class FakeLLM:
        def with_structured_output(self, schema, method=None, **kwargs):
            captured["method"] = method
            return FakeStructuredRunnable()

    result = graph._invoke_structured(FakeLLM(), object, [])

    assert captured["method"] == "json_schema"
    assert result == "ok"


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

    # _llm() constructs a real ChatGroq, which requires GROQ_API_KEY *at
    # construction time* even though nothing in this test ever calls Groq -
    # critic_node evaluates _llm() as an argument to _invoke_structured, so
    # it runs before the mock below ever gets a chance to intercept.
    monkeypatch.setattr(graph, "_llm", lambda: object())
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

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke_structured", always_fail)

    state = {
        "question": "Q",
        "draft_report": "R",
        "sources": [{"title": "t", "url": "http://x", "content": "c"}],
    }
    result = graph.critic_node(state)

    assert result["verification_status"] == "error"
    assert result["verification_valid"] is None


def test_critic_node_rejects_report_with_ungrounded_percentage(monkeypatch):
    # The LLM critic alone could be fooled into approving a fabricated
    # statistic; check_numeric_grounding is a deterministic second signal
    # that cannot be talked out of flagging a number that is not in any
    # source, regardless of what the LLM verdict says.
    class FakeResult:
        is_valid = True
        score = 0.95
        issues = []

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke_structured", lambda llm, schema, messages: FakeResult())

    state = {
        "question": "Q",
        "draft_report": "70% des entreprises ont adopte cette technologie.",
        "sources": [{"title": "t", "url": "http://x", "content": "aucune statistique citee"}],
    }
    result = graph.critic_node(state)

    assert result["verification_valid"] is False
    assert result["numeric_checked_claims"] == 1
    assert len(result["numeric_issues"]) == 1


def test_search_node_deduplicates_sources_across_queries(monkeypatch):
    monkeypatch.setattr(graph, "TavilySearch", lambda **kwargs: object())

    responses = {
        "question principale": {
            "results": [
                {"title": "A", "url": "http://x.com/a", "content": "contenu a"},
                {"title": "B", "url": "http://x.com/b", "content": "contenu b"},
            ]
        },
        "sous question": {
            "results": [
                {"title": "B bis", "url": "http://x.com/b", "content": "contenu b bis"},
                {"title": "C", "url": "http://x.com/c", "content": "contenu c"},
            ]
        },
    }
    monkeypatch.setattr(graph, "_search", lambda tool, query: responses[query])

    state = {"question": "question principale", "sub_questions": ["sous question"]}
    result = graph.search_node(state)

    urls = [source["url"] for source in result["sources"]]
    assert urls == ["http://x.com/a", "http://x.com/b", "http://x.com/c"]
    # First occurrence wins - the duplicate from the sub-question query must
    # not overwrite it.
    assert result["sources"][1]["title"] == "B"


def test_search_node_continues_after_one_query_fails(monkeypatch):
    monkeypatch.setattr(graph, "TavilySearch", lambda **kwargs: object())

    def fake_search(tool, query):
        if query == "question qui echoue":
            raise RuntimeError("network down")
        return {"results": [{"title": "A", "url": "http://x.com/a", "content": "c"}]}

    monkeypatch.setattr(graph, "_search", fake_search)

    state = {"question": "question qui echoue", "sub_questions": ["question ok"]}
    result = graph.search_node(state)

    assert [s["url"] for s in result["sources"]] == ["http://x.com/a"]


def test_writer_node_keeps_revision_count_at_zero_on_first_draft(monkeypatch):
    class FakeResponse:
        content = "premier rapport"

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke", lambda llm, messages: FakeResponse())

    state = {
        "question": "Q",
        "sources": [{"title": "t", "url": "http://x", "content": "c"}],
        "draft_report": "",
        "revision_count": 0,
        "verification_issues": [],
    }
    result = graph.writer_node(state)

    assert result["revision_count"] == 0
    assert result["draft_report"] == "premier rapport"


def test_writer_node_increments_revision_count_on_correction(monkeypatch):
    class FakeResponse:
        content = "rapport corrige"

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke", lambda llm, messages: FakeResponse())

    state = {
        "question": "Q",
        "sources": [{"title": "t", "url": "http://x", "content": "c"}],
        "draft_report": "rapport precedent",
        "revision_count": 0,
        "verification_issues": ["un probleme"],
    }
    result = graph.writer_node(state)

    assert result["revision_count"] == 1


def test_planner_node_skips_simple_questions_without_calling_the_llm(monkeypatch):
    calls = {"count": 0}

    def fail_if_called(llm, schema, messages):
        calls["count"] += 1
        raise AssertionError("should not be called for a simple question")

    monkeypatch.setattr(graph, "_invoke_structured", fail_if_called)

    state = {"question": "Quelle est la capitale de la France ?"}
    result = graph.planner_node(state)

    assert result == {"sub_questions": []}
    assert calls["count"] == 0


def test_planner_node_decomposes_a_complex_question(monkeypatch):
    class FakePlan:
        sub_questions = ["Sous-question A", "Sous-question B", "Sous-question C"]

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke_structured", lambda llm, schema, messages: FakePlan())

    state = {"question": "Compare les avantages et inconvenients de X et Y en detail."}
    result = graph.planner_node(state)

    # Truncated to MAX_SUBQUESTIONS even though the LLM returned more.
    assert result["sub_questions"] == ["Sous-question A", "Sous-question B"]


def test_planner_node_falls_back_to_no_subquestions_on_llm_failure(monkeypatch):
    def always_fail(llm, schema, messages):
        raise RuntimeError("Groq indisponible")

    monkeypatch.setattr(graph, "_llm", lambda: object())
    monkeypatch.setattr(graph, "_invoke_structured", always_fail)

    state = {"question": "Compare les avantages et inconvenients de X et Y en detail."}
    result = graph.planner_node(state)

    # The planner is optional: a failure here must not crash the graph,
    # it should just continue with no sub-questions.
    assert result == {"sub_questions": []}
