"""Property-based parity tests between pause-effect-rs worker and Python fallback."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from pause_effect.rust_core import extract_topics_py, extract_topics_rust


@given(
    text=st.text(
        alphabet=st.characters(categories=("L", "N", "Zs"), min_codepoint=32, max_codepoint=126)
        | st.sampled_from(["\n", ".", ",", ";", ":", "!"]),
        max_size=200,
    )
)
@settings(max_examples=30, deadline=None)
def test_rust_python_parity_property(text: str) -> None:
    rs = extract_topics_rust(text, language="en", top_k=10)
    py = extract_topics_py(text, language="en", top_k=10)
    assert rs.total_tokens == py.total_tokens
    assert [c.term for c in rs.concepts] == [c.term for c in py.concepts]
