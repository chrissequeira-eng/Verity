"""Path guard for the ingestion tool. Pure, so it is easy to unit test."""

from pathlib import Path


def resolve_document_path(path: str, root: Path) -> Path:
    """Resolve `path` inside `root`, or raise ValueError.

    Blocks absolute paths and ".." tricks that would escape the documents
    directory, so a tool caller can never ingest arbitrary files from disk.
    """
    root = root.resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"Path must stay inside the documents directory: {path!r}")
    if not target.exists():
        raise ValueError(f"No such file or folder: {path!r}")
    return target
