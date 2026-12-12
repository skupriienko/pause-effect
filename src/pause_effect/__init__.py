"""pause-effect — Prosodic & Orthographic Pause-Boundary Sparse Topic Extractor & Context Skeletonizer."""

from __future__ import annotations

from .accel import extract_topics_rust, has_rust_backend
from .engine import (
    compare_documents,
    compress_context,
    extract_topics,
    profile_cadence,
    render_pause_svg,
    sample_text,
)
from .models import (
    PAUSE_POLARITY,
    PAUSE_WEIGHTS,
    CadenceProfile,
    CompressedSkeleton,
    ConceptScore,
    PauseAnchor,
    PauseExtractionResult,
    PauseKind,
    SimilarityResult,
)

__version__ = "2.0.3"

__all__ = [
    "PAUSE_POLARITY",
    "PAUSE_WEIGHTS",
    "CadenceProfile",
    "CompressedSkeleton",
    "ConceptScore",
    "PauseAnchor",
    "PauseExtractionResult",
    "PauseKind",
    "SimilarityResult",
    "__version__",
    "compare_documents",
    "compress_context",
    "extract_topics",
    "extract_topics_rust",
    "has_rust_backend",
    "profile_cadence",
    "render_pause_svg",
    "sample_text",
]
