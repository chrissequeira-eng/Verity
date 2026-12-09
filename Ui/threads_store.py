"""Local list of conversations for the sidebar.

The API cannot list threads yet (that is GET /threads in v3), so this UI keeps
the ids it has seen in a small JSON file next to this module. When v3 lands,
replace load_threads() with a call to the API; the rest of the UI stays the same.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

STORE_PATH = Path(__file__).with_name(".verity_threads.json")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read() -> list[dict]:
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return []


def _write(threads: list[dict]) -> None:
    STORE_PATH.write_text(json.dumps(threads, indent=2), encoding="utf-8")


def load_threads() -> list[dict]:
    """Known conversations, most recently used first."""
    return sorted(_read(), key=lambda t: t["updated_at"], reverse=True)


def upsert_thread(thread_id: str, title: str | None = None) -> None:
    """Add a thread, or bump its timestamp. The title is only set when the thread is new."""
    threads = _read()
    for thread in threads:
        if thread["thread_id"] == thread_id:
            thread["updated_at"] = _now()
            break
    else:
        threads.append(
            {"thread_id": thread_id, "title": (title or thread_id)[:80], "updated_at": _now()}
        )
    _write(threads)


def remove_thread(thread_id: str) -> None:
    """Forget a thread locally. Does not delete anything on the server."""
    _write([t for t in _read() if t["thread_id"] != thread_id])
