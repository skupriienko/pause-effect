"""Throughput benchmark comparing Python vs Pure-Safe-Rust backends for pause-effect."""

from __future__ import annotations

import json
import time

from pause_effect import extract_topics, has_rust_backend, sample_text


def main() -> None:
    text = sample_text("en") * 5
    iters = 200

    t0 = time.perf_counter()
    py_res = None
    for _ in range(iters):
        py_res = extract_topics(text, use_rust=False)
    py_elapsed = max(time.perf_counter() - t0, 1e-9)

    rust_ok = has_rust_backend()
    rs_elapsed = py_elapsed
    if rust_ok:
        t1 = time.perf_counter()
        for _ in range(iters):
            extract_topics(text, use_rust=True)
        rs_elapsed = max(time.perf_counter() - t1, 1e-9)

    print(
        json.dumps(
            {
                "chars": len(text),
                "tokens": py_res.total_tokens if py_res else 0,
                "anchors": py_res.anchors_count if py_res else 0,
                "iterations": iters,
                "python_ops_per_sec": round(iters / py_elapsed, 2),
                "rust_enabled": rust_ok,
                "rust_ops_per_sec": round(iters / rs_elapsed, 2) if rust_ok else None,
                "speedup": round(py_elapsed / rs_elapsed, 2) if rust_ok else 1.0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
