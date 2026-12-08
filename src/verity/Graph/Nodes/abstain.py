from verity.Graph.Nodes._common import turn_messages
from verity.state import GraphState


def _closest_sources(state: GraphState, limit: int = 3) -> list[str]:
    seen: list[str] = []
    for doc in state.get("retrieved_docs", []):
        source = doc.metadata.get("source")
        if source and source not in seen:
            seen.append(source)
    return seen[:limit]


def abstain(state: GraphState) -> dict:
    """Terminal node when the system will not answer: rejected web search or retry cap hit."""
    if state.get("web_approved") is False:
        reason = "web_rejected"
        answer = "This question needs a web search, which was not approved, so I can't answer it reliably."
    else:
        reason = "retry_cap_reached"
        answer = "I couldn't find reliable support for an answer in the available documents."
        sources = _closest_sources(state)
        if sources:
            answer += " The closest sources I found were: " + ", ".join(sources) + "."
    return {
        "answer": answer,
        "citations": [],
        "final_status": "abstained",
        "abstain_reason": reason,
        "messages": turn_messages(state["question"], answer),
    }
