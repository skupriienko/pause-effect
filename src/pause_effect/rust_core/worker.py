"""Persistent binary-framed stdio worker bridge for pure-safe-Rust pause-effect-rs."""

from __future__ import annotations

import contextlib
import json
import shutil
import struct
import subprocess  # noqa: S404  # nosec B404
import sys
import threading
import weakref
from pathlib import Path
from typing import IO, Any

from ..engine import aggregate_concepts
from ..models import PauseAnchor, PauseExtractionResult, PauseKind
from .fallback import extract_topics_py

_HEADER = struct.Struct("<BI")


def _find_binary() -> Path | None:
    exe = ".exe" if sys.platform == "win32" else ""
    bin_name = f"pause-effect-rs{exe}"
    here = Path(__file__).resolve()
    candidates = [
        here.parents[1] / bin_name,
        here.parents[3] / "rust" / "target" / "release" / bin_name,
        here.parents[3] / "rust" / "target" / "debug" / bin_name,
    ]
    if len(here.parents) > 4:
        candidates.append(here.parents[4] / "rust" / "target" / "release" / bin_name)
    for cand in candidates:
        if cand.is_file():
            return cand
    found = shutil.which(bin_name)
    return Path(found) if found else None


def _read_exact(stream: IO[bytes], n: int) -> bytes:
    chunk = stream.read(n)
    if len(chunk) == n:
        return chunk
    if not chunk:
        raise EOFError("pause-effect-rs worker closed pipe")
    buf = bytearray(chunk)
    while len(buf) < n:
        part = stream.read(n - len(buf))
        if not part:
            raise EOFError("pause-effect-rs worker closed pipe")
        buf.extend(part)
    return bytes(buf)


def _terminate_proc_safely(proc: subprocess.Popen[bytes] | None, *, force_kill: bool = False) -> None:
    """Close pipes, terminate/kill live worker, and wait to prevent FD or zombie leaks."""
    if proc is None:
        return
    for stream in (proc.stdin, proc.stdout):
        if stream is not None:
            with contextlib.suppress(BrokenPipeError, OSError):
                stream.close()
    if proc.poll() is None:
        try:
            if force_kill:
                proc.kill()
            else:
                proc.terminate()
            proc.wait(timeout=2.0)
        except (OSError, subprocess.SubprocessError):
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                proc.kill()
                proc.wait(timeout=1.0)
    else:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            proc.wait(timeout=2.0)


def _terminate_proc_box(proc_box: list[subprocess.Popen[bytes] | None]) -> None:
    proc = proc_box[0]
    proc_box[0] = None
    _terminate_proc_safely(proc)


class _RustWorkerClient:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._bin_path = _find_binary()
        self._proc_box: list[subprocess.Popen[bytes] | None] = [None]
        self._finalizer = weakref.finalize(self, _terminate_proc_box, self._proc_box)

    @property
    def _proc(self) -> subprocess.Popen[bytes] | None:
        return self._proc_box[0]

    @_proc.setter
    def _proc(self, value: subprocess.Popen[bytes] | None) -> None:
        self._proc_box[0] = value

    @property
    def binary_path(self) -> Path | None:
        return self._bin_path

    def _ensure_proc(self) -> subprocess.Popen[bytes] | None:
        if self._bin_path is None:
            return None
        if self._proc is not None:
            if self._proc.poll() is None:
                return self._proc
            _terminate_proc_safely(self._proc)
            self._proc = None
        self._proc = subprocess.Popen(  # noqa: S603  # nosec B603
            [str(self._bin_path), "--worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        return self._proc

    def close(self) -> None:
        with self._lock:
            proc = self._proc
            if proc is not None:
                _terminate_proc_safely(proc)
                self._proc = None

    def kill(self) -> None:
        with self._lock:
            proc = self._proc
            if proc is not None:
                _terminate_proc_safely(proc, force_kill=True)
                self._proc = None

    def request(self, op: int, payload: bytes) -> bytes:
        with self._lock:
            for attempt in range(2):
                proc = self._ensure_proc()
                if proc is None or proc.stdin is None or proc.stdout is None:
                    raise RuntimeError("pause-effect-rs binary not available")
                try:
                    frame = _HEADER.pack(op, len(payload)) + payload if payload else _HEADER.pack(op, 0)
                    proc.stdin.write(frame)
                    status, resp_len = _HEADER.unpack(_read_exact(proc.stdout, 5))
                    resp = _read_exact(proc.stdout, resp_len) if resp_len else b""
                    if status != 0:
                        raise RuntimeError(resp.decode("utf-8", errors="replace"))
                    return resp
                except (BrokenPipeError, EOFError, OSError):
                    _terminate_proc_safely(self._proc)
                    self._proc = None
                    if attempt == 1:
                        raise
            raise RuntimeError("pause-effect-rs request failed")


_WORKER = _RustWorkerClient()


def close_worker() -> None:
    """Close the persistent pause-effect-rs worker process."""
    _WORKER.close()


def has_rust_backend() -> bool:
    """Return True if the pure-safe-Rust pause-effect-rs binary is available."""
    return _WORKER.binary_path is not None


def backend_info() -> dict[str, Any]:
    """Return active backend metadata."""
    bin_path = _WORKER.binary_path
    available = bin_path is not None
    path_str = str(bin_path) if available and bin_path is not None else ""
    return {
        "available": available,
        "backend": "rust" if available else "python",
        "binary_path": path_str,
        "library_path": path_str,
    }


def extract_topics_rust(
    text: str,
    *,
    language: str = "auto",
    top_k: int = 15,
    max_phrase_words: int = 3,
) -> PauseExtractionResult:
    """Execute sparse pause extraction using pure-safe-Rust worker, with Python fallback."""
    if _WORKER.binary_path is None:
        return extract_topics_py(
            text,
            language=language,
            top_k=top_k,
            max_phrase_words=max_phrase_words,
        )

    lang_bytes = language.encode("utf-8")
    text_bytes = text.encode("utf-8")
    req = struct.pack("<II", max(1, max_phrase_words), len(lang_bytes)) + lang_bytes + text_bytes
    resp = _WORKER.request(1, req)
    payload: dict[str, Any] = json.loads(resp.decode("utf-8"))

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
