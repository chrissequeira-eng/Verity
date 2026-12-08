"""The routers are pure functions of state, so they need no model."""

import pytest
from langchain_core.documents import Document

from verity.config import get_settings
from verity.Graph import routing


@pytest.fixture(autouse=True)
def _settings(monkeypatch):
    monkeypatch.setenv("VERITY_MAX_RETRIES", "2")
    monkeypatch.setenv("VERITY_MIN_RELEVANT_CHUNKS", "1")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _doc():
    return Document(page_content="x", metadata={"chunk_id": "a:0"})


@pytest.mark.parametrize(
    "route, expected",
    [("docs", "retrieve"), ("web", "approve_web"), ("direct", "direct_answer"), (None, "retrieve")],
)
def test_route_after_router(route, expected):
    assert routing.route_after_router({"route": route}) == expected


def test_route_after_approval():
    assert routing.route_after_approval({"web_approved": True}) == "web_search"
    assert routing.route_after_approval({"web_approved": False}) == "abstain"
    assert routing.route_after_approval({}) == "abstain"


def test_grading_enough_docs_goes_to_generate():
    assert routing.route_after_grading({"relevant_docs": [_doc()]}) == "generate"


def test_grading_too_few_retries_then_abstains():
    assert routing.route_after_grading({"relevant_docs": [], "retry_count": 0}) == "rewrite_query"
    assert routing.route_after_grading({"relevant_docs": [], "retry_count": 1}) == "rewrite_query"
    assert routing.route_after_grading({"relevant_docs": [], "retry_count": 2}) == "abstain"


def test_check_grounded_finalizes():
    assert routing.route_after_check({"grounded": True}) == "finalize"


def test_check_ungrounded_retries_then_abstains():
    assert routing.route_after_check({"grounded": False, "retry_count": 1}) == "rewrite_query"
    assert routing.route_after_check({"grounded": False, "retry_count": 2}) == "abstain"
    assert routing.route_after_check({"grounded": None, "retry_count": 2}) == "abstain"


def test_generate_answerable_goes_to_check():
    assert routing.route_after_generate({"answerable": True}) == "check_hallucination"


def test_generate_unanswerable_retries_then_abstains():
    assert routing.route_after_generate({"answerable": False, "retry_count": 0}) == "rewrite_query"
    assert routing.route_after_generate({"answerable": False, "retry_count": 2}) == "abstain"
    assert routing.route_after_generate({"answerable": None, "retry_count": 2}) == "abstain"
