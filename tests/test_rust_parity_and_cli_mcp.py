"""Red/Green tests for Pure-Safe-Rust worker parity, CLI commands, CWE-22 path guard, and MCP server."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from pause_effect import extract_topics, sample_text
from pause_effect.accel import extract_topics_rust, has_rust_backend
from pause_effect.cli import main as cli_main


def test_rust_backend_loaded_and_matches_python_parity() -> None:
    assert has_rust_backend() is True, "Expected compiled pure-safe-Rust binary pause-effect-rs"
    text = sample_text("en")
    py_res = extract_topics(text, top_k=12, use_rust=False)
    rs_res = extract_topics_rust(text, top_k=12)
    assert rs_res.backend == "rust"
    assert py_res.total_tokens == rs_res.total_tokens
    assert rs_res.anchors_count == py_res.anchors_count
    assert [c.term for c in rs_res.concepts[:5]] == [c.term for c in py_res.concepts[:5]]
    assert rs_res.fingerprint_sha256 == py_res.fingerprint_sha256


def test_cli_extract_compress_profile_bench_and_cwe22(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sample_file = tmp_path / "doc.txt"
    sample_file.write_text(sample_text("en"), encoding="utf-8")

    assert cli_main(["extract", "--file", str(sample_file), "--json"]) == 0
    ext_out = json.loads(capsys.readouterr().out)
    assert ext_out["anchors_count"] >= 10

    assert cli_main(["compress", "--file", str(sample_file), "--max-chars", "500", "--json"]) == 0
    comp_out = json.loads(capsys.readouterr().out)
    assert len(comp_out["compressed_text"]) <= 500

    assert cli_main(["profile", "--file", str(sample_file), "--json"]) == 0
    prof_out = json.loads(capsys.readouterr().out)
    assert prof_out["pause_count"] >= 10

    assert cli_main(["bench", "--iterations", "50", "--json"]) == 0
    bench_out = json.loads(capsys.readouterr().out)
    assert bench_out["iterations"] == 50
    assert bench_out["ops_per_sec"] > 0

    with pytest.raises(PermissionError):
        cli_main(["extract", "--file", "/etc/passwd"])


def test_stdio_mcp_server_protocol() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "pause_effect_extract",
                "arguments": {"text": sample_text("en"), "top_k": 8},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "pause_effect_compress",
                "arguments": {"text": sample_text("en"), "max_chars": 400},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "pause_effect_profile",
                "arguments": {"text": sample_text("en")},
            },
        },
    ]
    payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    proc = subprocess.run(
        [sys.executable, "-m", "pause_effect.cli", "mcp"],
        input=payload,
        text=True,
        capture_output=True,
        check=True,
        timeout=15,
    )
    responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(responses) == 5
    assert responses[0]["result"]["serverInfo"]["name"] == "pause-effect-mcp"
    tool_names = {t["name"] for t in responses[1]["result"]["tools"]}
    assert {
        "pause_effect_extract",
        "pause_effect_compress",
        "pause_effect_profile",
        "pause_effect_compare",
        "pause_effect_benchmark",
    }.issubset(tool_names)
    assert responses[2]["result"]["isError"] is False
    assert responses[2]["result"]["structuredContent"]["anchors_count"] >= 10
    assert len(responses[3]["result"]["structuredContent"]["compressed_text"]) <= 400
    assert responses[4]["result"]["structuredContent"]["pause_count"] >= 10
