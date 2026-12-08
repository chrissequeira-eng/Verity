import logging

from verity.Graph.Nodes._common import run_structured
from verity.Prompts import HALLUCINATION_PROMPT, format_chunks
from verity.schemas import GroundednessResult
from verity.state import GraphState

logger = logging.getLogger(__name__)


def check_hallucination(state: GraphState) -> dict:
    """Whole-answer judge. Fails closed: if the check itself breaks, the answer is not trusted."""
    answer = (state.get("answer") or "").strip()
    if not answer:
        return {"grounded": False, "unsupported_claims": ["(empty answer)"]}
    try:
        result = run_structured(
            HALLUCINATION_PROMPT,
            GroundednessResult,
            {"chunks": format_chunks(state.get("relevant_docs", [])), "answer": answer},
        )
    except Exception:
        logger.warning("check_hallucination failed; treating answer as ungrounded", exc_info=True)
        return {"grounded": False, "unsupported_claims": ["(verification failed)"]}
    return {
        "grounded": result.grounded and not result.unsupported_claims,
        "unsupported_claims": result.unsupported_claims,
    }
