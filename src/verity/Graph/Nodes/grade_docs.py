import logging

from verity.Graph.Nodes._common import run_structured
from verity.Prompts import GRADER_PROMPT, chunk_id, format_chunks
from verity.schemas import GradeResult
from verity.state import GraphState

logger = logging.getLogger(__name__)


def grade_docs(state: GraphState) -> dict:
    """One batched call: keep only the chunks the grader marks relevant."""
    docs = state.get("retrieved_docs", [])
    if not docs:
        return {"relevant_docs": []}
    try:
        result = run_structured(
            GRADER_PROMPT,
            GradeResult,
            {"question": state["question"], "chunks": format_chunks(docs)},
        )
        keep = set(result.relevant_ids)
        relevant = [doc for doc in docs if chunk_id(doc) in keep]
    except Exception:
        # Fail open: grading is a filter, and check_hallucination still guards the answer.
        logger.warning("grade_docs failed; keeping all retrieved chunks", exc_info=True)
        relevant = list(docs)
    return {"relevant_docs": relevant}
