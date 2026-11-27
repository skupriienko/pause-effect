"""Red/Green tests for pause-effect sparse topic extraction, prosodic tiers, and disambiguation."""

from __future__ import annotations

import pytest

from pause_effect import PauseKind, extract_topics, sample_text


def test_python_tutorial_sparse_sampling_and_topics() -> None:
    text = sample_text("en")
    res = extract_topics(text, top_k=12)
    assert res.total_tokens >= 180
    assert 0.01 <= res.sampling_ratio <= 0.15
    assert res.anchors_count >= 12
    assert len(res.concepts) >= 5
    terms = {c.term for c in res.concepts}
    assert any(t in terms for t in ("python", "standard library", "language", "programming"))
    assert len(res.fingerprint_sha256) == 64
    assert res.fingerprint_fnv1a64 != 0


def test_false_pause_immunity_urls_decimals_versions_thousands_and_abbrevs() -> None:
    text = (
        "Visit https://www.python.org/ or email ops@example.com for v2.0.0 and 3.14 benchmarks. "
        "We processed 1,000,000 records at 12:30:00 via std::vector::push_back in pause_effect.py. "
        "Dr. Smith, e.g., tested U.S.A. servers; performance remained deterministic."
    )
    res = extract_topics(text, top_k=15)
    anchor_tokens = {a.token for a in res.anchors}
    # False pauses inside URL, email, SemVer, float, thousands comma, timestamp, ::, file ext, and abbrevs must NOT fire
    for bad in ("https", "www", "python.org", "ops", "v2", "3", "1", "000", "12", "30", "std", "dr", "u.s.a"):
        assert bad not in anchor_tokens, f"False pause triggered on {bad!r} in {anchor_tokens}"
    # True sentence/clause boundaries MUST fire
    assert {"benchmarks", "deterministic"}.issubset(anchor_tokens) or "servers" in anchor_tokens


def test_ukrainian_abbreviations_and_unicode_extraction() -> None:
    text = (
        "Архітектура контексту: нейромережі обробляють тексти у м. Київ, вул. Хрещатик, "
        "проф. Коваленко дослідив алгоритми, тобто швидкодію, точність і стабільність."
    )
    res = extract_topics(text, language="auto", top_k=10)
    assert res.language == "uk"
    anchor_tokens = {a.token for a in res.anchors}
    assert "м" not in anchor_tokens
    assert "вул" not in anchor_tokens
    assert "проф" not in anchor_tokens
    terms = {c.term for c in res.concepts}
    assert any("швидкодію" in t or "стабільність" in t or "архітектура контексту" in t for t in terms)


def test_compound_phrase_extraction_and_theme_rheme_polarity() -> None:
    text = (
        "# Sparse Context Skeleton\n"
        "Theme Anchor: deterministic pause extraction.\n"
        "The system uses a fast state machine, avoiding neural inference overhead; "
        "finally it emits a verified receipt (zero-gpu mode)."
    )
    res = extract_topics(text, max_phrase_words=3, top_k=15)
    kinds = {a.kind for a in res.anchors}
    assert PauseKind.HEADING in kinds
    assert PauseKind.DEFINITIONAL in kinds
    assert PauseKind.TERMINAL in kinds
    assert PauseKind.SEMICOLON_DASH in kinds
    assert PauseKind.CLAUSE_COMMA in kinds
    assert PauseKind.PARENTHETICAL_QUOTE in kinds
    assert len(res.themes) >= 1
    assert len(res.rhemes) >= 1
    terms = {c.term for c in res.concepts}
    assert any(" " in t for t in terms), f"Expected multi-word compound phrases in {terms}"


def test_multilingual_de_fr_es_auto_detection() -> None:
    de = "Die Architektur des Systems ist schnell, deterministisch und sicher."
    fr = "La compression du contexte est rapide, fiable et modulaire."
    es = "La arquitectura del sistema es rápida, segura y eficiente."
    assert extract_topics(de).language == "de"
    assert extract_topics(fr).language == "fr"
    assert extract_topics(es).language == "es"


@pytest.mark.parametrize(
    "empty_input",
    ["", "   \n\t  ", "...,,,;;;", "🚀🔥✨"],
)
def test_empty_or_punctuation_only_inputs_are_safe(empty_input: str) -> None:
    res = extract_topics(empty_input)
    assert res.anchors_count == 0
    assert res.concepts == []
    assert res.sampling_ratio == 0.0
