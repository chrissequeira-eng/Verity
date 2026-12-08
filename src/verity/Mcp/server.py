"""FastMCP server: document search, document loading and web search as MCP tools.

Run it:
    uv run python -m verity.mcp.server                       # stdio (for MCP clients that spawn it)
    uv run python -m verity.mcp.server --transport http      # http://127.0.0.1:8001/mcp

The tools wrap the same functions the graph uses (search_chunks, ingest_path,
search_web), so there is one implementation behind both.
"""

import argparse
from pathlib import Path

from fastmcp import FastMCP # type: ignore
from fastmcp.exceptions import ToolError  # type: ignore
from langchain_core.documents import Document # type: ignore
from pydantic import BaseModel # type: ignore

from verity.config import get_settings
from verity.Ingestion import ingest_path
from verity.Mcp.paths import resolve_document_path
from verity.Retrieval import search_chunks
from verity.Retrieval.web import search_web

MAX_RESULTS = 20

mcp = FastMCP(
    name="verity",
    instructions=(
        "Tools for a document question-answering system. Use search_documents for questions "
        "about the user's documents, web_search only for outside or current information, "
        "and load_document to add files to the document store."
    ),
)


class ChunkResult(BaseModel):
    chunk_id: str
    source: str  # file name for documents, URL for web results
    page: int | None = None
    text: str
    distance: float | None = None  # document search only; lower means closer


class IngestSummary(BaseModel):
    files_ingested: int
    chunks_added: int
    skipped: list[str]  # "<source>: <reason>"


def _clamp(n: int) -> int:
    return max(1, min(n, MAX_RESULTS))


def _to_result(doc: Document) -> ChunkResult:
    meta = doc.metadata
    return ChunkResult(
        chunk_id=str(meta.get("chunk_id", "")),
        source=str(meta.get("source", "unknown")),
        page=meta.get("page"),
        text=doc.page_content,
        distance=meta.get("distance"),
    )


@mcp.tool
def search_documents(query: str, k: int = 5) -> list[ChunkResult]:
    """Vector search over the ingested documents. Returns the k closest chunks."""
    return [_to_result(doc) for doc in search_chunks(query, k=_clamp(k))]


@mcp.tool
def load_document(path: str) -> IngestSummary:
    """Ingest a file or folder into the document store.

    `path` is relative to the configured documents directory (VERITY_DOCUMENTS_DIR).
    Supported types: PDF, Markdown, text, HTML.
    """
    try:
        target = resolve_document_path(path, Path(get_settings().documents_dir))
    except ValueError as exc:
        raise ToolError(str(exc)) from exc
    report = ingest_path(target)
    return IngestSummary(
        files_ingested=report.files_ingested,
        chunks_added=report.chunks_added,
        skipped=[f"{source}: {reason}" for source, reason in report.skipped],
    )


@mcp.tool
def web_search(query: str, max_results: int = 5) -> list[ChunkResult]:
    """Search the web. Use only for outside or current information."""
    return [_to_result(doc) for doc in search_web(query, max_results=_clamp(max_results))]


def main() -> None:
    parser = argparse.ArgumentParser(prog="verity.mcp.server")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport="http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
