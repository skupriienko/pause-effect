"""Command-line interface for pause-effect v2.0.0 with CWE-22 path containment."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

from . import __version__
from .engine import (
    compare_documents,
    compress_context,
    extract_topics,
    profile_cadence,
    render_pause_svg,
    sample_text,
)
from .mcp_server import run_stdio_server


def _resolve_cli_path(raw_path: str) -> Path:
    candidate = Path(raw_path).expanduser().resolve()
    allowed_roots = (
        Path.cwd().resolve(),
        Path.home().resolve(),
        Path(tempfile.gettempdir()).resolve(),
    )
    if not any(candidate == root or candidate.is_relative_to(root) for root in allowed_roots):
        raise PermissionError(f"Path '{raw_path}' escapes sanctioned roots (CWE-22 guard)")
    if not candidate.is_file():
        raise FileNotFoundError(f"File not found: {raw_path}")
    return candidate


def _load_text(file_arg: str | None, text_arg: str | None, lang: str) -> str:
    if text_arg is not None:
        return text_arg
    if file_arg is not None:
        return _resolve_cli_path(file_arg).read_text(encoding="utf-8")
    return sample_text("uk" if lang == "uk" else "en")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pause-effect",
        description="Prosodic & Orthographic Pause-Boundary Sparse Topic Extractor & Zero-GPU Context Skeletonizer",
    )
    parser.add_argument("-v", "--version", action="version", version=f"pause-effect {__version__}")
    sub = parser.add_subparsers(dest="command")

    for cmd_name in ("extract", "compress", "profile", "svg"):
        p = sub.add_parser(cmd_name)
        p.add_argument("--file", default=None, help="Input text/markdown file")
        p.add_argument("--text", default=None, help="Inline text input")
        p.add_argument("--language", default="auto", help="Language (auto, en, uk, de, fr, es)")
        p.add_argument("--json", action="store_true", help="Emit JSON output")
        if cmd_name == "extract":
            p.add_argument("--top-k", type=int, default=15)
            p.add_argument("--include-anchors", action="store_true")
        elif cmd_name == "compress":
            p.add_argument("--target-ratio", type=float, default=0.25)
            p.add_argument("--max-chars", type=int, default=8000)
        elif cmd_name == "svg":
            p.add_argument("--top-k", type=int, default=15)
            p.add_argument("--title", default="Pause-Effect Topical Salience")

    p_cmp = sub.add_parser("compare")
    p_cmp.add_argument("--file-a", required=True)
    p_cmp.add_argument("--file-b", required=True)
    p_cmp.add_argument("--language", default="auto")
    p_cmp.add_argument("--json", action="store_true")

    p_bench = sub.add_parser("bench")
    p_bench.add_argument("--file", default=None)
    p_bench.add_argument("--iterations", type=int, default=200)
    p_bench.add_argument("--json", action="store_true")

    p_sample = sub.add_parser("sample")
    p_sample.add_argument("--language", default="en")
    p_sample.add_argument("--json", action="store_true")

    sub.add_parser("mcp", help="Run Stdio JSON-RPC 2.0 MCP server (pause-effect-mcp)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = getattr(args, "command", None)

    if cmd == "mcp":
        run_stdio_server()
        return 0

    if cmd == "sample":
        txt = sample_text(args.language)
        if args.json:
            print(json.dumps({"language": args.language, "text": txt}, indent=2, ensure_ascii=False))
        else:
            print(txt)
        return 0

    if cmd == "extract":
        txt = _load_text(args.file, args.text, args.language)
        res = extract_topics(txt, language=args.language, top_k=args.top_k)
        if args.json:
            print(json.dumps(res.to_dict(include_anchors=args.include_anchors), indent=2, ensure_ascii=False))
        else:
            print(
                f"pause-effect ({res.backend}, lang={res.language}): "
                f"{res.anchors_count}/{res.total_tokens} tokens ({res.sampling_ratio:.2%})"
            )
            for c in res.concepts:
                print(f"  - {c.term:<24} score={c.score:.3f} ({c.occurrences}x, {c.dominant_kind})")
        return 0

    if cmd == "compress":
        txt = _load_text(args.file, args.text, args.language)
        skel = compress_context(txt, target_ratio=args.target_ratio, max_chars=args.max_chars, language=args.language)
        if args.json:
            print(json.dumps(skel.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(skel.compressed_text)
        return 0

    if cmd == "profile":
        txt = _load_text(args.file, args.text, args.language)
        prof = profile_cadence(txt, language=args.language)
        if args.json:
            print(json.dumps(prof.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(
                f"Cadence ({prof.language}): pauses={prof.pause_count}, "
                f"density={prof.pause_density:.3f}, burstiness={prof.burstiness:.3f}, "
                f"entropy={prof.tier_entropy_bits:.3f} bits"
            )
        return 0

    if cmd == "compare":
        txt_a = _resolve_cli_path(args.file_a).read_text(encoding="utf-8")
        txt_b = _resolve_cli_path(args.file_b).read_text(encoding="utf-8")
        sim = compare_documents(txt_a, txt_b, language=args.language)
        if args.json:
            print(json.dumps(sim.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(
                f"cosine={sim.cosine_similarity:.4f}, jaccard={sim.jaccard_similarity:.4f}, "
                f"shared={', '.join(sim.shared_terms[:10])}"
            )
        return 0

    if cmd == "svg":
        txt = _load_text(args.file, args.text, args.language)
        print(render_pause_svg(txt, top_k=args.top_k, title=args.title))
        return 0

    if cmd == "bench":
        txt = _load_text(args.file, None, "en")
        iters = max(1, int(args.iterations))
        t0 = time.perf_counter()
        last = None
        for _ in range(iters):
            last = extract_topics(txt)
        elapsed = max(time.perf_counter() - t0, 1e-9)
        payload = {
            "iterations": iters,
            "elapsed_sec": round(elapsed, 6),
            "ops_per_sec": round(iters / elapsed, 2),
            "backend": last.backend if last else "python",
            "sampling_ratio": round(last.sampling_ratio, 6) if last else 0.0,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(
                f"Benchmarked {iters} extractions in {elapsed:.4f}s "
                f"({payload['ops_per_sec']} ops/sec, backend={payload['backend']})"
            )
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
