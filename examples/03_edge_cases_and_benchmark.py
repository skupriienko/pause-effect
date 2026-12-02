"""Edge cases (empty, abbreviations, decimals) and Python-vs-Rust check."""

from __future__ import annotations

from pause_effect import extract_topics
from pause_effect.rust_core import extract_topics_py, extract_topics_rust


def main() -> None:
    print("Empty:", extract_topics("").concepts)
    tricky = "Visit https://www.python.org/ for v2.0.0 and 3.14 benchmarks. Dr. Smith tested 1,000 servers."
    rs = extract_topics_rust(tricky)
    py = extract_topics_py(tricky)
    print("Rust backend:", rs.backend, "concepts:", len(rs.concepts))
    print("Python backend:", py.backend, "concepts:", len(py.concepts))


if __name__ == "__main__":
    main()
