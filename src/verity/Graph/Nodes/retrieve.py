from verity.Retrieval import search_chunks
from verity.state import GraphState


def retrieve(state: GraphState) -> dict:
    """Plain vector search with the rewritten query if there is one."""
    query = state.get("rewritten_query") or state["question"]
    return {
        "retrieved_docs": search_chunks(query),
        # a new pass starts here, so clear the previous pass's verdict
        "answerable": None,
        "grounded": None,
        "unsupported_claims": [],
    }
