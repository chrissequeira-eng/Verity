"""Request and response shapes for the API."""

from typing import Literal

from pydantic import BaseModel, Field

ThreadIdStr = Field(default=None, pattern=r"^[A-Za-z0-9_\-]{1,128}$")


# ---------- requests ----------
class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    thread_id: str | None = ThreadIdStr
    stream: bool = True


class ApproveRequest(BaseModel):
    approved: bool
    stream: bool = True


# ---------- query results ----------
class CitationModel(BaseModel):
    source: str
    chunk_id: str


class FinalResult(BaseModel):
    thread_id: str
    answer: str
    citations: list[CitationModel]
    final_status: Literal["answered", "abstained"]
    abstain_reason: Literal["retry_cap_reached", "web_rejected"] | None = None
    path: list[str]  # nodes run in this request (a resumed run lists only the resumed part)
    retry_count: int
    latency_seconds: float


class PendingApproval(BaseModel):
    action: str
    query: str
    message: str


class QueryResponse(BaseModel):
    """Body of /query and /approve when stream is false."""

    status: Literal["complete", "awaiting_approval"]
    thread_id: str
    result: FinalResult | None = None
    pending_approval: PendingApproval | None = None


# ---------- threads ----------
class MessageModel(BaseModel):
    role: str  # human or ai
    content: str


class ThreadState(BaseModel):
    thread_id: str
    status: Literal["idle", "awaiting_approval"]
    pending_approval: PendingApproval | None = None
    messages: list[MessageModel]


# ---------- ingest and documents ----------
class SkippedFile(BaseModel):
    source: str
    reason: str


class IngestResponse(BaseModel):
    files_ingested: int
    chunks_added: int
    skipped: list[SkippedFile]


class DocumentInfo(BaseModel):
    source: str
    chunks: int


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]
    total_chunks: int


# ---------- health ----------
class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ReadyResponse(BaseModel):
    status: Literal["ready", "unavailable"]
    problems: list[str] = []
