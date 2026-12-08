"""The ingestion tool must never read outside the documents directory."""

import pytest # type: ignore
from verity.Mcp.paths import resolve_document_path


def test_relative_path_inside_root_is_allowed(tmp_path):
    (tmp_path / "samples").mkdir()
    assert resolve_document_path("samples", tmp_path) == (tmp_path / "samples").resolve()


def test_parent_traversal_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="inside the documents directory"):
        resolve_document_path("../outside", tmp_path)


def test_absolute_path_outside_root_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="inside the documents directory"):
        resolve_document_path("/etc/passwd", tmp_path)


def test_missing_path_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="No such file"):
        resolve_document_path("nope.pdf", tmp_path)
