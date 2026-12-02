"""Mutation-killing boundary tests for pause-effect."""

from __future__ import annotations

from pause_effect.rust_core import extract_topics_py
from pause_effect.stopwords import is_stopword


def test_mutation_stopwords_and_fallback() -> None:
    assert is_stopword("the", "en") is True
    assert is_stopword("postgresql", "en") is False
    res = extract_topics_py("# Heading\nPostgreSQL: deterministic routing, fast failover.", language="en", top_k=5)
    assert res.backend == "python"
    assert res.total_tokens > 0
    assert any(c.term == "postgresql" for c in res.concepts)
