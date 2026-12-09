import json

import pytest

from verity.Api.streaming import ActiveThreads, ThreadBusy, format_sse


def test_format_sse_has_event_and_json_data():
    frame = format_sse("node", {"node": "retrieve"})
    assert frame.startswith("event: node\ndata: ")
    assert frame.endswith("\n\n")
    assert json.loads(frame.split("data: ")[1]) == {"node": "retrieve"}


def test_hold_blocks_a_second_run_on_the_same_thread():
    active = ActiveThreads()
    with active.hold("t1"):
        assert active.is_active("t1")
        with pytest.raises(ThreadBusy):
            with active.hold("t1"):
                pass
        with active.hold("t2"):  # other threads are unaffected
            pass
    assert not active.is_active("t1")


def test_hold_is_released_after_an_error():
    active = ActiveThreads()
    with pytest.raises(RuntimeError):
        with active.hold("t1"):
            raise RuntimeError("boom")
    assert not active.is_active("t1")
