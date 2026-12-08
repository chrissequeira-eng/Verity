from verity.Retrieval.web import search_web
from verity.state import GraphState


def web_search(state: GraphState) -> dict:
    query = state.get("rewritten_query") or state["question"]
    return {
        "retrieved_docs": search_web(query),
        "answerable": None,
        "grounded": None,
        "unsupported_claims": [],
    }
