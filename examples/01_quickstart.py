"""Quickstart example for pause-effect v2.0.0."""

from __future__ import annotations

from pause_effect import compress_context, extract_topics, profile_cadence
from pause_effect.rust_core import backend_info


def main() -> None:
    print("Backend:", backend_info())
    text = (
        "# Sparse Context\n"
        "Invariant: deterministic pauses, fast routing. "
        "We deployed PostgreSQL outbox workers; duplicate webhooks fell to zero."
    )
    res = extract_topics(text, top_k=8)
    print("Topics:", [c.term for c in res.concepts])
    compressed = compress_context(text, max_chars=120)
    print("Compressed:", compressed.compressed_text)
    cadence = profile_cadence(text)
    print("Cadence burstiness:", cadence.burstiness)


if __name__ == "__main__":
    main()
