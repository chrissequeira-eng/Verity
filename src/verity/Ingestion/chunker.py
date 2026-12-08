"""Split Documents into chunks and give every chunk a stable id."""

import hashlib
from collections import defaultdict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from verity.config import get_settings


def make_doc_id(source: str) -> str:
    """Short stable id derived from the source name."""
    return hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]


def chunk_documents(docs: list[Document]) -> list[Document]:
    """Split documents and stamp metadata: doc_id, chunk_index, chunk_id.

    chunk_id is "<doc_id>:<index>". It is deterministic, so re-ingesting the
    same file upserts the same rows instead of duplicating them, and it is the
    id the grader, generator and citations all use.
    """
    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        add_start_index=True,
    )
    counters: dict[str, int] = defaultdict(int)
    chunks: list[Document] = []
    for chunk in splitter.split_documents(docs):
        if not chunk.page_content.strip():
            continue
        source = chunk.metadata["source"]
        doc_id = make_doc_id(source)
        index = counters[source]
        counters[source] += 1
        chunk.metadata.update(
            doc_id=doc_id,
            chunk_index=index,
            chunk_id=f"{doc_id}:{index}",
        )
        chunks.append(chunk)
    return chunks
