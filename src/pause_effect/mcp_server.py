"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server for pause-effect (`pause-effect-mcp`)."""

from __future__ import annotations

import json
import sys
import time
from typing import Any, TextIO

from . import __version__
from .engine import compare_documents, compress_context, extract_topics, profile_cadence, sample_text

MCP_PROTOCOL_VERSION = "2024-11-05"
_SUPPORTED_PROTOCOL_VERSIONS: frozenset[str] = frozenset(
    {
        "2024-11-05",
        "2025-03-26",
        "2025-06-18",
        "2025-11-25",
        "2026-07-28",
    }
)
_MAX_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "pause_effect_extract",
        "description": "Extract top concepts, Theme/Rheme polarity, and sampling ratio from prosodic pause boundaries (1/15..1/50 tokens).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "language": {"type": "string", "default": "auto"},
                "top_k": {"type": "integer", "default": 15},
                "max_phrase_words": {"type": "integer", "default": 3},
                "include_anchors": {"type": "boolean", "default": False},
            },
            "required": ["text"],
        },
    },
    {
        "name": "pause_effect_compress",
        "description": "Compress long text into a prosodic skeleton under target_ratio and max_chars (zero-GPU LLM context & hook guard).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "target_ratio": {"type": "number", "default": 0.25},
                "max_chars": {"type": "integer", "default": 8000},
                "language": {"type": "string", "default": "auto"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "pause_effect_profile",
        "description": "Profile prosodic cadence, clause-length burstiness, and pause-tier Shannon entropy.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "language": {"type": "string", "default": "auto"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "pause_effect_compare",
        "description": "Compute O(k) cosine & Jaccard topical similarity between two texts over pause-anchor vectors.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text_a": {"type": "string"},
                "text_b": {"type": "string"},
                "language": {"type": "string", "default": "auto"},
            },
            "required": ["text_a", "text_b"],
        },
    },
    {
        "name": "pause_effect_benchmark",
        "description": "Run pause-effect throughput benchmark on sample or provided text.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "iterations": {"type": "integer", "default": 100},
            },
        },
    },
]


def _dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "pause_effect_extract":
        res = extract_topics(
            str(args.get("text", "")),
            language=str(args.get("language", "auto")),
            top_k=int(args.get("top_k", 15)),
            max_phrase_words=int(args.get("max_phrase_words", 3)),
        )
        return res.to_dict(include_anchors=bool(args.get("include_anchors", False)))
    if name == "pause_effect_compress":
        res_c = compress_context(
            str(args.get("text", "")),
            target_ratio=float(args.get("target_ratio", 0.25)),
            max_chars=int(args.get("max_chars", 8000)),
            language=str(args.get("language", "auto")),
        )
        return res_c.to_dict()
    if name == "pause_effect_profile":
        res_p = profile_cadence(
            str(args.get("text", "")),
            language=str(args.get("language", "auto")),
        )
        return res_p.to_dict()
    if name == "pause_effect_compare":
        res_s = compare_documents(
            str(args.get("text_a", "")),
            str(args.get("text_b", "")),
            language=str(args.get("language", "auto")),
        )
        return res_s.to_dict()
    if name == "pause_effect_benchmark":
        txt = str(args.get("text") or sample_text("en"))
        iters = max(1, int(args.get("iterations", 100)))
        t0 = time.perf_counter()
        last = None
        for _ in range(iters):
            last = extract_topics(txt)
        elapsed = max(time.perf_counter() - t0, 1e-9)
        return {
            "iterations": iters,
            "elapsed_sec": round(elapsed, 6),
            "ops_per_sec": round(iters / elapsed, 2),
            "backend": last.backend if last else "python",
            "sampling_ratio": round(last.sampling_ratio, 6) if last else 0.0,
        }
    raise KeyError(f"Unknown tool: {name}")


def handle_jsonrpc(req: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 MCP message."""
    req_id = req.get("id")
    method = str(req.get("method", ""))
    params = req.get("params") or {}
    if req_id is None or method.startswith(("notifications/", "$/")):
        return None
    if method == "initialize":
        req_ver = str(params.get("protocolVersion", ""))
        ver = req_ver if req_ver in _SUPPORTED_PROTOCOL_VERSIONS else MCP_PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": ver,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "pause-effect-mcp", "version": __version__},
            },
        }
    if method in ("ping", "logging/setLevel"):
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = str(params.get("name", ""))
        args = params.get("arguments") or {}
        try:
            out = _dispatch_tool(name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(out, indent=2, ensure_ascii=False)}],
                    "structuredContent": out,
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _read_bounded_line(stream: TextIO, max_bytes: int = _MAX_LINE_BYTES) -> tuple[str, bool]:
    """Read one line bounded by max_bytes without OOM on unbounded lines."""
    chunk = stream.readline(max_bytes + 1)
    if not chunk:
        return "", False
    if not chunk.endswith("\n") and len(chunk) > max_bytes:
        while True:
            rest = stream.readline(65536)
            if not rest or rest.endswith("\n"):
                break
        return "", True
    if len(chunk.rstrip("\r\n").encode("utf-8")) > max_bytes:
        return "", True
    return chunk, False


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    """Run line-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""
    inp = stdin or sys.stdin
    out = stdout or sys.stdout
    while True:
        line, too_long = _read_bounded_line(inp)
        if too_long:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": f"Request line exceeds {_MAX_LINE_BYTES} bytes"},
            }
            out.write(json.dumps(err) + "\n")
            out.flush()
            continue
        if not line:
            break
        raw = line.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except json.JSONDecodeError as exc:
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            out.write(json.dumps(err) + "\n")
            out.flush()
            continue
        resp = handle_jsonrpc(req)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out.flush()
