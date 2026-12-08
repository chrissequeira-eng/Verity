from verity.Graph.Nodes._common import history, run_structured
from verity.Prompts import GENERATOR_PROMPT, chunk_id, format_chunks
from verity.schemas import AnswerWithCitations
from verity.state import GraphState


def generate(state: GraphState) -> dict:
    """Answer from the graded chunks only, with citations to their ids."""
    docs = state["relevant_docs"]
    result = run_structured(
        GENERATOR_PROMPT,
        AnswerWithCitations,
        {
            "question": state["question"],
            "chunks": format_chunks(docs),
            "history": history(state),
        },
    )
    by_id = {chunk_id(doc): doc for doc in docs}
    citations = [
        {"source": by_id[cid].metadata.get("source", "unknown"), "chunk_id": cid}
        for cid in dict.fromkeys(result.cited_chunk_ids)  # dedupe, keep order
        if cid in by_id  # drop ids the model invented
    ]
    return {
        "answerable": result.answerable,
        "answer": result.answer.strip(),
        "citations": citations if result.answerable else [],
    }
