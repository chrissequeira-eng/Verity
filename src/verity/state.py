"""Graph state for Verity v1.

One shared state flows through every node. Each field has a single owner
(the node that writes it), noted in the comments, so traces in LangSmith
stay easy to read. Nodes return partial updates; routers only read state.
"""

from typing import Annotated, Literal, TypedDict

from langchain_core.documents import Document
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

Route = Literal["docs", "web", "direct"]
FinalStatus = Literal["answered", "abstained"]
AbstainReason = Literal["retry_cap_reached", "web_rejected"]


class Citation(TypedDict):
    source: str  # document name or URL
    chunk_id: str  # id of the chunk that supports the claim


class InputState(TypedDict):
    """What the API passes in for each turn."""

    question: str


class OutputState(TypedDict):
    """What the API gets back for each turn."""

    answer: str
    citations: list[Citation]
    final_status: FinalStatus
    abstain_reason: AbstainReason | None


class GraphState(TypedDict, total=False):
    # --- conversation (persisted across turns by the checkpointer) ---
    messages: Annotated[list[AnyMessage], add_messages]  # finalize / abstain append the turn

    # --- per-turn fields (reset by route_question at the start of each turn) ---
    question: str  # input
    route: Route | None  # route_question
    rewritten_query: str | None  # rewrite_query
    retrieved_docs: list[Document]  # retrieve / web_search (replaced on each pass)
    relevant_docs: list[Document]  # grade_docs
    answer: str | None  # generate / direct_answer
    answerable: bool | None  # generate (False = the chunks cannot answer the question)
    citations: list[Citation]  # generate
    grounded: bool | None  # check_hallucination
    unsupported_claims: list[str]  # check_hallucination
    web_approved: bool | None  # approve_web (set from the human's resume value)
    retry_count: int  # rewrite_query increments; routers compare to the cap in config
    final_status: FinalStatus | None  # finalize / abstain
    abstain_reason: AbstainReason | None  # abstain


# route_question returns these defaults first so a new turn never inherits
# leftovers from the previous turn on the same thread.
TURN_DEFAULTS: dict = {
    "route": None,
    "rewritten_query": None,
    "retrieved_docs": [],
    "relevant_docs": [],
    "answer": None,
    "answerable": None,
    "citations": [],
    "grounded": None,
    "unsupported_claims": [],
    "web_approved": None,
    "retry_count": 0,
    "final_status": None,
    "abstain_reason": None,
}
