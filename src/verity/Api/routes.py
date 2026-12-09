"""The v1 endpoints. Handlers are plain `def`, so FastAPI runs them in a thread pool
(the graph, ingestion and vector store are all synchronous)."""

import os
import urllib.request
import uuid
from collections.abc import Iterator
from pathlib import Path

import psycopg
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from langgraph.types import Command

from verity.Api.deps import get_active_threads, get_graph
from verity.Api.models import (
    ApproveRequest,
    DocumentInfo,
    DocumentsResponse,
    FinalResult,
    HealthResponse,
    IngestResponse,
    MessageModel,
    PendingApproval,
    QueryRequest,
    QueryResponse,
    ReadyResponse,
    SkippedFile,
    ThreadState,
)
from verity.Api.service import (
    Event,
    get_snapshot,
    messages_view,
    pending_approval,
    run_graph,
    thread_exists,
)
from verity.Api.streaming import ActiveThreads, ThreadBusy, format_sse
from verity.config import get_settings
from verity.Ingestion import SUPPORTED_SUFFIXES, ingest_path
from verity.Retrieval import list_sources

router = APIRouter()

BUSY_MESSAGE = "A run is already in progress for this thread."


# ---------------------------------------------------------------- health
@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/ready", response_model=ReadyResponse)
def ready():
    settings = get_settings()
    problems: list[str] = []
    try:
        with psycopg.connect(settings.pg_conninfo, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except Exception:
        problems.append("postgres")
    try:
        urllib.request.urlopen(f"{settings.ollama_base_url}/api/tags", timeout=3)
    except Exception:
        problems.append("ollama")
    if problems:
        return JSONResponse(status_code=503, content={"status": "unavailable", "problems": problems})
    return ReadyResponse(status="ready")


# ---------------------------------------------------------------- ingest
def _save_limited(upload: UploadFile, target: Path, limit_bytes: int) -> None:
    """Stream an upload to disk, refusing files over the limit. Writes to a temp file
    first so a failed upload never destroys an existing document."""
    temp = target.with_name(target.name + ".part")
    written = 0
    try:
        with temp.open("wb") as out:
            while chunk := upload.file.read(1024 * 1024):
                written += len(chunk)
                if written > limit_bytes:
                    raise HTTPException(
                        413, f"{upload.filename} is larger than {limit_bytes // (1024 * 1024)} MB"
                    )
                out.write(chunk)
        os.replace(temp, target)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


@router.post("/ingest", response_model=IngestResponse)
def ingest(files: list[UploadFile] = File(...)) -> IngestResponse:
    settings = get_settings()
    upload_dir = settings.upload_path
    upload_dir.mkdir(parents=True, exist_ok=True)
    limit_bytes = settings.max_upload_mb * 1024 * 1024

    files_ingested = 0
    chunks_added = 0
    skipped: list[SkippedFile] = []

    for upload in files:
        name = Path(upload.filename or "").name  # drops any folder part of the name
        if not name:
            skipped.append(SkippedFile(source="(unnamed)", reason="missing file name"))
            continue
        if Path(name).suffix.lower() not in SUPPORTED_SUFFIXES:
            skipped.append(SkippedFile(source=name, reason="unsupported file type"))
            continue

        target = upload_dir / name
        _save_limited(upload, target, limit_bytes)
        report = ingest_path(target)
        files_ingested += report.files_ingested
        chunks_added += report.chunks_added
        skipped.extend(SkippedFile(source=s, reason=r) for s, r in report.skipped)

    return IngestResponse(files_ingested=files_ingested, chunks_added=chunks_added, skipped=skipped)


# ---------------------------------------------------------------- query / approve
def _sse_stream(graph, active: ActiveThreads, thread_id: str, payload) -> Iterator[str]:
    yield format_sse("thread", {"thread_id": thread_id})
    try:
        with active.hold(thread_id):
            for event, data in run_graph(graph, thread_id, payload):
                yield format_sse(event, data)
    except ThreadBusy:
        yield format_sse("error", {"type": "ThreadBusy", "message": BUSY_MESSAGE})


def _to_query_response(thread_id: str, events: list[Event]) -> QueryResponse:
    event, data = events[-1]
    if event == "error":
        raise HTTPException(500, f"{data['type']}: {data['message']}")
    if event == "approval_required":
        return QueryResponse(
            status="awaiting_approval",
            thread_id=thread_id,
            pending_approval=PendingApproval(
                action=data["action"], query=data["query"], message=data["message"]
            ),
        )
    return QueryResponse(status="complete", thread_id=thread_id, result=FinalResult(**data))


def _respond(graph, active: ActiveThreads, thread_id: str, payload, stream: bool):
    if active.is_active(thread_id):
        raise HTTPException(409, BUSY_MESSAGE)
    if stream:
        return StreamingResponse(
            _sse_stream(graph, active, thread_id, payload),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    try:
        with active.hold(thread_id):
            events = list(run_graph(graph, thread_id, payload))
    except ThreadBusy:
        raise HTTPException(409, BUSY_MESSAGE)
    return _to_query_response(thread_id, events)


@router.post("/query", response_model=QueryResponse)
def query(
    body: QueryRequest,
    graph=Depends(get_graph),
    active: ActiveThreads = Depends(get_active_threads),
):
    thread_id = body.thread_id or str(uuid.uuid4())
    if body.thread_id and pending_approval(get_snapshot(graph, thread_id)):
        raise HTTPException(
            409, "This thread is waiting for approval. Call /threads/{thread_id}/approve first."
        )
    return _respond(graph, active, thread_id, {"question": body.question}, body.stream)


@router.post("/threads/{thread_id}/approve", response_model=QueryResponse)
def approve(
    thread_id: str,
    body: ApproveRequest,
    graph=Depends(get_graph),
    active: ActiveThreads = Depends(get_active_threads),
):
    snapshot = get_snapshot(graph, thread_id)
    if not thread_exists(snapshot):
        raise HTTPException(404, "Unknown thread.")
    if not pending_approval(snapshot):
        raise HTTPException(409, "This thread is not waiting for approval.")
    return _respond(graph, active, thread_id, Command(resume=body.approved), body.stream)


# ---------------------------------------------------------------- threads / documents
@router.get("/threads/{thread_id}", response_model=ThreadState)
def get_thread(thread_id: str, graph=Depends(get_graph)) -> ThreadState:
    snapshot = get_snapshot(graph, thread_id)
    if not thread_exists(snapshot):
        raise HTTPException(404, "Unknown thread.")
    pending = pending_approval(snapshot)
    return ThreadState(
        thread_id=thread_id,
        status="awaiting_approval" if pending else "idle",
        pending_approval=PendingApproval(**pending) if pending else None,
        messages=[MessageModel(**m) for m in messages_view(snapshot.values)],
    )


@router.get("/documents", response_model=DocumentsResponse)
def documents() -> DocumentsResponse:
    sources = list_sources()
    return DocumentsResponse(
        documents=[DocumentInfo(source=s, chunks=c) for s, c in sources],
        total_chunks=sum(c for _, c in sources),
    )
