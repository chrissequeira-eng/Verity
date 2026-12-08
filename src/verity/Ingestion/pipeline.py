"""Ingestion pipeline: files -> documents -> chunks -> vector store."""

from dataclasses import dataclass, field
from pathlib import Path

from verity.Ingestion.chunker import chunk_documents
from verity.Ingestion.loader import is_supported, iter_supported_files, load_file
from verity.Retrieval.vectorstore import add_chunks


@dataclass
class IngestReport:
    files_ingested: int = 0
    chunks_added: int = 0
    skipped: list[tuple[str, str]] = field(default_factory=list)  # (source, reason)


def ingest_path(path: str | Path) -> IngestReport:
    """Ingest one file or every supported file under a directory.

    Known v1 limit: re-ingesting a file that became shorter leaves its old tail
    chunks in the store, because ids are upserted but never deleted.
    """
    root = Path(path)
    if not root.exists():
        raise FileNotFoundError(root)

    report = IngestReport()
    if root.is_file() and not is_supported(root):
        report.skipped.append((root.name, "unsupported file type"))
        return report

    base = root if root.is_dir() else root.parent
    for file in iter_supported_files(root):
        source = file.relative_to(base).as_posix()
        try:
            docs = load_file(file, source=source)
        except Exception as exc:  # one bad file should not stop the batch
            report.skipped.append((source, f"load failed: {exc}"))
            continue
        if not docs:
            report.skipped.append((source, "no extractable text (scanned PDF?)"))
            continue
        chunks = chunk_documents(docs)
        report.chunks_added += add_chunks(chunks)
        report.files_ingested += 1
    return report
