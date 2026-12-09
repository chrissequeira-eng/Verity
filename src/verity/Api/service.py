"""Runs the graph for the API: streaming events, approval state and thread views."""

import logging
import time
from collections.abc import Iterator
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

logger = logging.getLogger(__name__)

Event = tuple[str, dict[str, Any]]  # (event name, data)


def run_config(thread_id: str) -> dict:
    return {
        "configurable": {"thread_id": thread_id},
        "tags": ["api"],
        "metadata": {"thread_id": thread_id},  # find a conversation's traces in LangSmith
        "run_name": "verity_graph",
    }


def get_snapshot(graph, thread_id: str):
    return graph.get_state(run_config(thread_id))


def thread_exists(snapshot) -> bool:
    return snapshot.created_at is not None or bool(snapshot.values)


def pending_approval(snapshot) -> dict | None:
    """The payload of the interrupt the thread is waiting on, if any."""
    for task in snapshot.tasks:
        for interrupt in task.interrupts:
            return dict(interrupt.value)
    return None


def _role(message: BaseMessage) -> str:
    if isinstance(message, HumanMessage):
        return "human"
    if isinstance(message, AIMessage):
        return "ai"
    return message.type


def messages_view(values: dict) -> list[dict]:
    return [
        {"role": _role(m), "content": str(m.content)} for m in values.get("messages", [])
    ]


def run_graph(graph, thread_id: str, payload) -> Iterator[Event]:
    """Run (or resume) the graph and yield events.

    Yields one "node" event per finished node, then either "approval_required"
    (the graph paused at approve_web) or "final". Any failure becomes an "error" event.
    """
    config = run_config(thread_id)
    path: list[str] = []
    started = time.perf_counter()
    try:
        for chunk in graph.stream(payload, config, stream_mode="updates"):
            for node in chunk:
                if node == "__interrupt__":
                    continue
                path.append(node)
                yield "node", {"node": node}

        snapshot = get_snapshot(graph, thread_id)
        pending = pending_approval(snapshot)
        if pending:
            yield "approval_required", {"thread_id": thread_id, **pending}
            return

        values = snapshot.values
        yield "final", {
            "thread_id": thread_id,
            "answer": values.get("answer") or "",
            "citations": values.get("citations", []),
            "final_status": values.get("final_status") or "answered",
            "abstain_reason": values.get("abstain_reason"),
            "path": path,
            "retry_count": values.get("retry_count", 0),
            "latency_seconds": round(time.perf_counter() - started, 2),
        }
    except Exception as exc:
        logger.exception("Graph run failed for thread %s", thread_id)
        yield "error", {"type": type(exc).__name__, "message": str(exc)}
