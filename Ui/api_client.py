"""Thin HTTP client for the Verity API. Streaming and non-streaming calls produce
the same (event, data) pairs, so the UI has one code path."""

from collections.abc import Iterator
from typing import Any

import requests

from sse import iter_sse

Event = tuple[str, dict[str, Any]]


class ApiError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


def _raise_for_status(resp: requests.Response) -> None:
    if resp.status_code < 400:
        return
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        detail = resp.text
    raise ApiError(resp.status_code, str(detail))


class VerityClient:
    def __init__(self, base_url: str, timeout: int = 600):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout  # local models can be slow, especially on a cold start

    # ---- health ----
    def ready(self) -> tuple[bool, list[str]]:
        resp = requests.get(f"{self.base_url}/ready", timeout=5)
        data = resp.json()
        return resp.status_code == 200, data.get("problems", [])

    # ---- documents ----
    def documents(self) -> dict:
        resp = requests.get(f"{self.base_url}/documents", timeout=30)
        _raise_for_status(resp)
        return resp.json()

    def ingest(self, files: list[tuple[str, bytes, str]]) -> dict:
        payload = [("files", (name, data, mime or "application/octet-stream")) for name, data, mime in files]
        resp = requests.post(f"{self.base_url}/ingest", files=payload, timeout=self.timeout)
        _raise_for_status(resp)
        return resp.json()

    # ---- threads ----
    def thread(self, thread_id: str) -> dict | None:
        resp = requests.get(f"{self.base_url}/threads/{thread_id}", timeout=30)
        if resp.status_code == 404:
            return None
        _raise_for_status(resp)
        return resp.json()

    # ---- runs ----
    def query_events(self, question: str, thread_id: str | None, stream: bool) -> Iterator[Event]:
        body = {"question": question, "thread_id": thread_id}
        yield from self._events("/query", body, stream)

    def approve_events(self, thread_id: str, approved: bool, stream: bool) -> Iterator[Event]:
        yield from self._events(f"/threads/{thread_id}/approve", {"approved": approved}, stream)

    def _events(self, path: str, body: dict, stream: bool) -> Iterator[Event]:
        url = f"{self.base_url}{path}"
        body = {**body, "stream": stream}
        if stream:
            with requests.post(url, json=body, stream=True, timeout=(5, self.timeout)) as resp:
                _raise_for_status(resp)
                resp.encoding = "utf-8"
                yield from iter_sse(resp.iter_lines(decode_unicode=True))
            return

        resp = requests.post(url, json=body, timeout=self.timeout)
        _raise_for_status(resp)
        data = resp.json()
        yield "thread", {"thread_id": data["thread_id"]}
        if data["status"] == "awaiting_approval":
            yield "approval_required", {"thread_id": data["thread_id"], **data["pending_approval"]}
        else:
            yield "final", data["result"]
