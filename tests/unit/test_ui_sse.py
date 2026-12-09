import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ui"))

from sse import iter_sse  # noqa: E402


def test_parses_events_in_order():
    lines = ["event: thread", 'data: {"thread_id": "t1"}', "", "event: node", 'data: {"node": "retrieve"}', ""]
    assert list(iter_sse(lines)) == [("thread", {"thread_id": "t1"}), ("node", {"node": "retrieve"})]


def test_ignores_comments_and_handles_missing_final_blank_line():
    lines = [": keep-alive", "event: final", 'data: {"answer": "x"}']
    assert list(iter_sse(lines)) == [("final", {"answer": "x"})]


def test_event_defaults_to_message():
    assert list(iter_sse(['data: {"a": 1}', ""])) == [("message", {"a": 1})]
