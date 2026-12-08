"""Conditional-edge functions. Pure: they only read state (and settings), never call a model."""

from typing import Literal

from verity.config import get_settings
from verity.state import GraphState


def route_after_router(state: GraphState) -> Literal["retrieve", "approve_web", "direct_answer"]:
    mapping = {"docs": "retrieve", "web": "approve_web", "direct": "direct_answer"}
    return mapping.get(state.get("route") or "docs", "retrieve")


def route_after_approval(state: GraphState) -> Literal["web_search", "abstain"]:
    return "web_search" if state.get("web_approved") else "abstain"


def _retry_or_abstain(state: GraphState) -> Literal["rewrite_query", "abstain"]:
    if state.get("retry_count", 0) < get_settings().max_retries:
        return "rewrite_query"
    return "abstain"


def route_after_grading(state: GraphState) -> Literal["generate", "rewrite_query", "abstain"]:
    if len(state.get("relevant_docs", [])) >= get_settings().min_relevant_chunks:
        return "generate"
    return _retry_or_abstain(state)


def route_after_generate(state: GraphState) -> Literal["check_hallucination", "rewrite_query", "abstain"]:
    if state.get("answerable"):
        return "check_hallucination"
    return _retry_or_abstain(state)


def route_after_check(state: GraphState) -> Literal["finalize", "rewrite_query", "abstain"]:
    if state.get("grounded"):
        return "finalize"
    return _retry_or_abstain(state)
