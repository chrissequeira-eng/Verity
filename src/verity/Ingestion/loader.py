"""Load source files into LangChain Documents.

v1 supports PDF, Markdown/plain text (Notion exports) and HTML (Confluence
exports). Scanned PDFs have no text layer and are reported as skipped; OCR is
a later addition.
"""

import re
from collections.abc import Iterator
from pathlib import Path

from bs4 import BeautifulSoup
from langchain_core.documents import Document
from pypdf import PdfReader

SUPPORTED_SUFFIXES = {".pdf", ".md", ".markdown", ".txt", ".html", ".htm"}


def is_supported(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_SUFFIXES


def iter_supported_files(path: Path) -> Iterator[Path]:
    """Yield supported files under `path` (a file or a directory), in stable order."""
    if path.is_file():
        if is_supported(path):
            yield path
        return
    for candidate in sorted(path.rglob("*")):
        if candidate.is_file() and is_supported(candidate):
            yield candidate


def load_file(path: Path, source: str | None = None) -> list[Document]:
    """Load one file. `source` is the name stored in metadata and shown in citations."""
    source = source or path.name
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _load_pdf(path, source)
    if suffix in {".html", ".htm"}:
        return _load_html(path, source)
    if suffix in {".md", ".markdown", ".txt"}:
        return _load_text(path, source)
    raise ValueError(f"Unsupported file type: {suffix}")


def _load_pdf(path: Path, source: str) -> list[Document]:
    reader = PdfReader(str(path))
    docs = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            docs.append(
                Document(
                    page_content=text,
                    metadata={"source": source, "page": page_number, "file_type": "pdf"},
                )
            )
    return docs


def _load_html(path: Path, source: str) -> list[Document]:
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else None
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n")).strip()
    if not text:
        return []
    metadata = {"source": source, "file_type": "html"}
    if title:
        metadata["title"] = title
    return [Document(page_content=text, metadata=metadata)]


def _load_text(path: Path, source: str) -> list[Document]:
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return []
    file_type = "markdown" if path.suffix.lower() in {".md", ".markdown"} else "text"
    return [Document(page_content=text, metadata={"source": source, "file_type": file_type})]
