"""Small stdlib-only helpers: SSE formatting and the one-active-run-per-thread guard."""

import json
import threading
from collections.abc import Generator
from contextlib import contextmanager


def format_sse(event: str, data: dict) -> str:
    """One Server-Sent Event frame."""
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


class ThreadBusy(Exception):
    """A run is already in progress for this thread."""


class ActiveThreads:
    """Tracks which threads have a run in progress (per process; v1 runs one worker)."""

    def __init__(self) -> None:
        self._active: set[str] = set()
        self._lock = threading.Lock()

    def is_active(self, thread_id: str) -> bool:
        with self._lock:
            return thread_id in self._active

    @contextmanager
    def hold(self, thread_id: str) -> Generator[None, None, None]:
        with self._lock:
            if thread_id in self._active:
                raise ThreadBusy(thread_id)
            self._active.add(thread_id)
        try:
            yield
        finally:
            with self._lock:
                self._active.discard(thread_id)
