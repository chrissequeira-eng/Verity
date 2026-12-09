import logging

from verity.Graph.Nodes._common import history, run_structured
from verity.Prompts import REWRITE_PROMPT, REWRITE_RETRY_NOTE, describe_failure
from verity.schemas import RewriteResult
from verity.state import GraphState

logger = logging.getLogger(__name__)


def _same(a: str, b: str) -> bool:
    """Equal ignoring case and extra whitespace."""
    return " ".join(a.lower().split()) == " ".join(b.lower().split())


def _rewrite(state: GraphState, previous: str, feedback: str) -> str:
    result = run_structured(
        REWRITE_PROMPT,
        RewriteResult,
        {
            "question": state["question"],
            "previous_query": previous,
            "feedback": feedback,
            "history": history(state),
        },
    )
    return result.rewritten_query.strip()


def rewrite_query(state: GraphState) -> dict:
    """Rewrite the search query after a failed grade or grounding check and count the retry.

    If the model hands back the previous query, ask once more with a stronger instruction.
    """
    previous = state.get("rewritten_query") or state["question"]
    feedback = describe_failure(
        state.get("unsupported_claims", []),
        len(state.get("relevant_docs", [])),
        state.get("answerable"),
    )
    try:
        rewritten = _rewrite(state, previous, feedback)
        if not rewritten or _same(rewritten, previous):
            logger.info("rewrite_query repeated the previous query; asking again")
            rewritten = _rewrite(state, previous, f"{feedback} {REWRITE_RETRY_NOTE}")
        if not rewritten:
            rewritten = previous
        elif _same(rewritten, previous):
            logger.warning("rewrite_query still repeated the previous query: %r", previous)
    except Exception:
        logger.warning("rewrite_query failed; reusing the previous query", exc_info=True)
        rewritten = previous
    return {"rewritten_query": rewritten, "retry_count": state.get("retry_count", 0) + 1}