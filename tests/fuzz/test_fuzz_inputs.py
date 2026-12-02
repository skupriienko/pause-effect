"""Fuzz tests for malformed, empty, and edge-case inputs in pause-effect."""

from __future__ import annotations

import pytest

from pause_effect import compress_context, extract_topics, profile_cadence


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "   \n\n\t  ",
        "v2.0.0 3.14 Dr. Smith 1,000 https://example.com/a/b",
        "Архітектура: нейромережі працюють у м. Київ, забезпечуючи швидкість.",
        "\x00\x01\x02",
    ],
)
def test_fuzz_pause_effect(payload: str) -> None:
    res = extract_topics(payload)
    assert isinstance(res.concepts, list)
    comp = compress_context(payload, max_chars=120)
    assert isinstance(comp.compressed_text, str)
    cad = profile_cadence(payload)
    assert -1.0 <= cad.burstiness <= 1.0


@pytest.mark.fuzz_long
def test_fuzz_long_input() -> None:
    text = "Invariant: deterministic pauses, fast routing. " * 200
    res = extract_topics(text, top_k=10)
    assert len(res.concepts) <= 10
