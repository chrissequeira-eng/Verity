"""Vector store wrapper (pgvector). The rest of the code only uses add_chunks and search_chunks."""

from functools import lru_cache

from langchain_core.documents import Document
from langchain_postgres import PGVector
from langsmith import traceable

from verity.config import get_settings
from verity.llm import get_embeddings


@lru_cache
def get_vectorstore() -> PGVector:
    settings = get_settings()
    return PGVector(
        embeddings=get_embeddings(),
        collection_name=settings.collection_name,
        connection=settings.pg_dsn,
        use_jsonb=True,
    )


def add_chunks(chunks: list[Document]) -> int:
    """Embed and store chunks. Uses chunk_id as the row id, so repeats are upserts."""
    if not chunks:
        return 0
    get_vectorstore().add_documents(
        chunks, ids=[chunk.metadata["chunk_id"] for chunk in chunks]
    )
    return len(chunks)


@traceable(run_type="retriever", name="search_chunks")
def search_chunks(query: str, k: int | None = None) -> list[Document]:
    """Plain vector search (v1). Each result carries metadata["distance"] (lower is closer)."""
    k = k or get_settings().retrieval_k
    results = get_vectorstore().similarity_search_with_score(query, k=k)
    docs = []
    for doc, distance in results:
        doc.metadata["distance"] = float(distance)
        docs.append(doc)
    return docs
