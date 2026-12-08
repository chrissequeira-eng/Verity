"""Web search tool (v1: DuckDuckGo through the `ddgs` package, no API key).

Results are shaped like retrieved chunks (source = URL, chunk_id = "web:<hash>")
so grading, generation and citations treat them exactly like document chunks.
"""

import hashlib
import logging

from langchain_core.documents import Document
from langsmith import traceable

from verity.config import get_settings

logger = logging.getLogger(__name__)


@traceable(run_type="retriever", name="search_web")
def search_web(query: str, max_results: int | None = None) -> list[Document]:
    from ddgs import DDGS

    limit = max_results or get_settings().web_max_results
    try:
        results = DDGS().text(query, max_results=limit)
    except Exception:
        logger.warning("Web search failed", exc_info=True)
        return []

    docs = []
    for result in results:
        url = result.get("href") or result.get("url")
        body = (result.get("body") or "").strip()
        if not url or not body:
            continue
        title = (result.get("title") or "").strip()
        docs.append(
            Document(
                page_content=f"{title}\n{body}".strip(),
                metadata={
                    "source": url,
                    "title": title,
                    "file_type": "web",
                    "chunk_id": f"web:{hashlib.sha1(url.encode('utf-8')).hexdigest()[:10]}",
                },
            )
        )
    return docs
