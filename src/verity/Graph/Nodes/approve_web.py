from langgraph.types import interrupt

from verity.state import GraphState


def approve_web(state: GraphState) -> dict:
    """Human-in-the-loop gate. Pauses the graph until the caller resumes with approve/reject.

    The node re-runs from the top on resume, so it must stay free of side effects.
    Resume value: True / False, or {"approved": bool}.
    """
    query = state.get("rewritten_query") or state["question"]
    decision = interrupt(
        {
            "action": "web_search",
            "query": query,
            "message": f"Allow a web search for: {query!r}?",
        }
    )
    approved = decision.get("approved") if isinstance(decision, dict) else decision
    return {"web_approved": bool(approved)}
