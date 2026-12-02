"""Pure-Python 1:1 fallback for pause-effect sparse pause extraction."""

from __future__ import annotations

from ..engine import aggregate_concepts, scan_pauses_python
from ..models import PauseExtractionResult


def extract_topics_py(
    text: str,
    *,
    language: str = "auto",
    top_k: int = 15,
    max_phrase_words: int = 3,
) -> PauseExtractionResult:
    """Execute sparse pause extraction using pure Python."""
    resolved_lang, total_tokens, anchors = scan_pauses_python(
        text,
        language=language,
        max_phrase_words=max_phrase_words,
    )
    return aggregate_concepts(
        anchors,
        language=resolved_lang,
        backend="python",
        total_tokens=total_tokens,
        top_k=top_k,
    )
