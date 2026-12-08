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


def test_worker_gc_and_mcp_2026_and_line_guard() -> None:
    import gc
    import io
    import json
    import weakref

    from pause_effect.mcp_server import _MAX_LINE_BYTES, run_stdio_server
    from pause_effect.rust_core.worker import _RustWorkerClient

    client = _RustWorkerClient()
    ref = weakref.ref(client)
    assert client.binary_path is not None
    del client
    gc.collect()
    assert ref() is None

    oversized = "a" * (_MAX_LINE_BYTES + 10)
    init_req = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2026-07-28"}}
    )
    inp = io.StringIO(f"{oversized}\n{init_req}\n")
    out = io.StringIO()
    run_stdio_server(stdin=inp, stdout=out)
    resps = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
    assert len(resps) == 2
    assert resps[0]["error"]["code"] == -32600
    assert resps[1]["result"]["protocolVersion"] == "2026-07-28"
