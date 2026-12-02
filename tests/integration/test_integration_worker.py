"""Integration tests for zero-unsafe, zero-C-ABI invariant and CLI."""

from __future__ import annotations

from pathlib import Path

from pause_effect import compress_context, extract_topics


def test_zero_unsafe_and_zero_c_abi_invariant() -> None:
    repo = Path(__file__).resolve().parents[2]
    if repo.name == "mutants":
        repo = repo.parent
    rs_files = list((repo / "rust" / "src").rglob("*.rs"))
    assert rs_files
    for sf in rs_files:
        txt = sf.read_text(encoding="utf-8")
        assert "#![forbid(unsafe_code)]" in txt
        for tok in ('extern "C"', "cdylib", "ctypes", "pyo3", "unsafe ", "unsafe{"):
            assert tok not in txt

    cargo_toml = (repo / "rust" / "Cargo.toml").read_text(encoding="utf-8")
    assert "cdylib" not in cargo_toml

    for pf in (repo / "src").rglob("*.py"):
        txt = pf.read_text(encoding="utf-8")
        assert "ctypes" not in txt
        assert "cdylib" not in txt


def test_end_to_end_extract_and_compress() -> None:
    text = "# Overview\nDeterministic pause extraction keeps focal nouns. Latency fell from 420 ms to 19 ms."
    res = extract_topics(text, top_k=5)
    assert res.backend == "rust"
    assert len(res.concepts) >= 1
    comp = compress_context(text, max_chars=80)
    assert len(comp.compressed_text) <= 80
