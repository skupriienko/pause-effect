"""Pure-safe-Rust worker bridge and pure-Python fallback for pause-effect."""

from __future__ import annotations

from .fallback import extract_topics_py
from .worker import (
    backend_info,
    close_worker,
    extract_topics_rust,
    has_rust_backend,
)

__all__ = [
    "backend_info",
    "close_worker",
    "extract_topics_py",
    "extract_topics_rust",
    "has_rust_backend",
]
