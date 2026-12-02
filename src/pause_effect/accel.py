"""Compatibility shim re-exporting pause_effect.rust_core worker bridge."""

from __future__ import annotations

from .rust_core import (
    backend_info,
    close_worker,
    extract_topics_rust,
    has_rust_backend,
)

__all__ = [
    "backend_info",
    "close_worker",
    "extract_topics_rust",
    "has_rust_backend",
]
