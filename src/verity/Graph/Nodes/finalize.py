from verity.Graph.Nodes._common import turn_messages
from verity.state import GraphState


def finalize(state: GraphState) -> dict:
    """Terminal node for answered turns (docs, web and direct paths)."""
    answer = state.get("answer") or ""
    return {
        "final_status": "answered",
        "abstain_reason": None,
        "messages": turn_messages(state["question"], answer),
    }
