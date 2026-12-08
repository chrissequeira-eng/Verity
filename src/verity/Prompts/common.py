"""Helpers shared by the prompt modules."""

from langchain_core.documents import Document


def chunk_id(doc: Document) -> str:
    """Stable id of a chunk. Set at ingestion (and by web_search for web results)."""
    return str(doc.metadata["chunk_id"])


def format_chunks(docs: list[Document]) -> str:
    """Render chunks for a prompt, each tagged with the id the model must cite."""
    if not docs:
        return "(no chunks)"
    parts = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        parts.append(
            f"[chunk_id: {chunk_id(doc)} | source: {source}]\n{doc.page_content.strip()}"
        )
    return "\n\n---\n\n".join(parts)
