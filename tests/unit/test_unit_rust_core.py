"""Unit tests for pause_effect.rust_core and accel shim."""

from __future__ import annotations

from pathlib import Path

from pause_effect.accel import backend_info, close_worker, extract_topics_rust, has_rust_backend
from pause_effect.rust_core import extract_topics_py


def test_rust_backend_and_shim() -> None:
    assert has_rust_backend() is True
    info = backend_info()
    assert info["backend"] == "rust"
    assert info["available"] is True
    assert Path(info["binary_path"]).is_file()
    assert Path(info["library_path"]).is_file()


def test_extract_topics_rust_and_fallback_parity() -> None:
    close_worker()
    text = "# Architecture\nInvariant: deterministic pauses, fast routing."
    rs = extract_topics_rust(text, top_k=10)
    py = extract_topics_py(text, top_k=10)
    assert rs.backend == "rust"
    assert py.backend == "python"
    assert [c.term for c in rs.concepts] == [c.term for c in py.concepts]
