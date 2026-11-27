"""In-process C-ABI ctypes loader for compiled Rust libpause_effect_rs accelerator."""

from __future__ import annotations

import ctypes
import json
import sys
from pathlib import Path
from typing import Any

from .engine import aggregate_concepts, scan_pauses_python
from .models import PauseAnchor, PauseExtractionResult, PauseKind


def _candidate_library_paths() -> list[Path]:
    pkg_dir = Path(__file__).resolve().parent
    repo_root = pkg_dir.parent.parent
    if sys.platform == "darwin":
        lib_name = "libpause_effect_rs.dylib"
    elif sys.platform == "win32":
        lib_name = "pause_effect_rs.dll"
    else:
        lib_name = "libpause_effect_rs.so"
    return [
        pkg_dir / lib_name,
        repo_root / "rust" / "target" / "release" / lib_name,
        repo_root / "rust" / "target" / "debug" / lib_name,
    ]


class _RustBinding:
    def __init__(self) -> None:
        self.lib: ctypes.CDLL | None = None
        for path in _candidate_library_paths():
            if path.is_file():
                try:
                    loaded = ctypes.CDLL(str(path))
                    loaded.pause_effect_scan_json.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t]
                    loaded.pause_effect_scan_json.restype = ctypes.c_void_p
                    loaded.pause_effect_free_string.argtypes = [ctypes.c_void_p]
                    loaded.pause_effect_free_string.restype = None
                    self.lib = loaded
                    break
                except OSError:
                    continue


_BINDING: _RustBinding | None = None


def _get_binding() -> _RustBinding:
    global _BINDING
    if _BINDING is None:
        _BINDING = _RustBinding()
    return _BINDING


def has_rust_backend() -> bool:
    """Return True if the compiled Rust cdylib is loaded in-process."""
    return _get_binding().lib is not None


def extract_topics_rust(
    text: str,
    *,
    language: str = "auto",
    top_k: int = 15,
    max_phrase_words: int = 3,
) -> PauseExtractionResult:
    """Execute sparse pause extraction using the Rust C-ABI cdylib, with Python fallback."""
    lib = _get_binding().lib
    if lib is None:
        resolved_lang, total_tokens, anchors = scan_pauses_python(
            text, language=language, max_phrase_words=max_phrase_words
        )
        return aggregate_concepts(
            anchors,
            language=resolved_lang,
            backend="python",
            total_tokens=total_tokens,
            top_k=top_k,
        )

    ptr = lib.pause_effect_scan_json(
        text.encode("utf-8"),
        language.encode("utf-8"),
        ctypes.c_size_t(max(1, max_phrase_words)),
    )
    if not ptr:
        raise RuntimeError("Rust pause_effect_scan_json returned NULL")
    try:
        raw_bytes = ctypes.cast(ptr, ctypes.c_char_p).value
        if raw_bytes is None:
            raise RuntimeError("Rust pause_effect_scan_json returned empty pointer")
        payload: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
    finally:
        lib.pause_effect_free_string(ptr)

    anchors = [
        PauseAnchor(
            token=str(item["token"]),
            phrase=str(item["phrase"]),
            kind=PauseKind(str(item["kind"])),
            weight=float(item["weight"]),
            polarity=str(item["polarity"]),
            position_ratio=float(item["position_ratio"]),
            char_offset=int(item["char_offset"]),
        )
        for item in payload.get("anchors", [])
    ]
    return aggregate_concepts(
        anchors,
        language=str(payload.get("language", "en")),
        backend="rust",
        total_tokens=int(payload.get("total_tokens", 0)),
        top_k=top_k,
    )
