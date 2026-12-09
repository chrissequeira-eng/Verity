"""Server-Sent Events parser (stdlib only)."""

import json
from collections.abc import Iterable, Iterator
from typing import Any


def iter_sse(lines: Iterable[str | None]) -> Iterator[tuple[str, Any]]:
    """Turn raw SSE lines into (event, data) pairs, parsing each data payload as JSON."""
    event: str | None = None
    data_lines: list[str] = []
    for line in lines:
        if line is None:
            continue
        if line == "":  # a blank line ends one event
            if data_lines:
                yield event or "message", json.loads("\n".join(data_lines))
            event, data_lines = None, []
            continue
        if line.startswith(":"):  # comment / keep-alive
            continue
        field, _, value = line.partition(":")
        if value.startswith(" "):
            value = value[1:]
        if field == "event":
            event = value
        elif field == "data":
            data_lines.append(value)
    if data_lines:  # stream ended without a trailing blank line
        yield event or "message", json.loads("\n".join(data_lines))
