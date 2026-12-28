# pause-effect

[![Version: 2.0.2](https://img.shields.io/badge/version-2.0.2-blue.svg)](CHANGELOG.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Rust: 2021 safe](https://img.shields.io/badge/rust-forbid(unsafe_code)-orange.svg)](rust/Cargo.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Dependencies: Zero](https://img.shields.io/badge/dependencies-0%20(pure%20stdlib)-10b981.svg)](#installation)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Types: Mypy Strict](https://img.shields.io/badge/types-mypy%20strict-blue.svg)](https://mypy-lang.org/)

> **Prosodic & Orthographic Pause-Boundary Sparse Topic Extractor, Zero-GPU Context Skeletonizer, and Cadence Profiler (`v2.0.2`)**  
> Extract focal concepts, compress long LLM prompts under 8,000-character hook limits, and profile prosodic burstiness by scanning only **1/15 to 1/50 (`2%–8%`)** of tokens anchored at verified pause boundaries — with **zero runtime dependencies** and an optional **pure-safe-Rust (`#![forbid(unsafe_code)]`) worker (`pause-effect-rs --worker`)**.

![Pause-Effect Legacy Concept](docs/assets/pause_effect.png)

---

## The Problem — Standard NLP pipelines (`TF-IDF`, `TextRank`, `YAKE`) and neural prompt compressors (`LLMLingua`) must score **every token** in a document — requiring stopwords + tokenizers + model weights or $O(N^2)$ Transformer perplexity passes.

**Pause-Effect** exploits a linguistic and mechanistic-interpretability invariant:
1. **End-Focus & Theme–Rheme Structure:** Writers place high-entropy focal nouns and compound concepts immediately before **prosodic/orthographic pauses** (`.`, `,`, `;`, `:`, `!`, `?`, `—`, `)` and `#` headings).
2. **Transformer Attention Sinks:** Mechanistic interpretability research shows Transformer attention heads aggregate clause-level summary representations directly onto punctuation boundary tokens.

By running a single $O(N)$ finite-state pass that extracts **only** the tokens/phrases anchored at verified pause boundaries:
- **Zero GPU / Zero LLM API cost** (`dependencies = []`)
- **False-Pause Immune:** Disambiguates URLs (`https://www.python.org/`), emails, decimals (`3.14`), SemVer (`v2.0.0`), thousands commas (`1,000`), timestamps (`12:30:00`), `::` scope operators, file extensions (`pause_effect.py`), and English/Ukrainian abbreviations (`e.g.`, `Dr.`, `U.S.A.`, `м.`, `вул.`, `проф.`).
- **6-Tier Weighted Taxonomy & Theme–Rheme Polarity:** Distinguishes `HEADING` (`3.0`), `DEFINITIONAL` (`2.4`), `TERMINAL` (`2.0`), `SEMICOLON_DASH` (`1.6`), `CLAUSE_COMMA` (`1.2`), and `PARENTHETICAL_QUOTE` (`1.1`), extracting multi-word compound phrases up to `max_phrase_words`.

---

## Measured Benchmark (10,000 chars / 1,575 tokens / 131 pause anchors)

| Backend | Throughput (`ops/sec`) | Speedup | Dependencies |
| :--- | :---: | :---: | :---: |
| **Pure Python (`engine.py`)** | `142.87 ops/sec` | `1.00x` | `0` (stdlib only) |
| **Pure-Safe-Rust Worker (`rust_core`)** | **`533.70 ops/sec`** | **`3.74x`** | `0` (pure Rust `std`) |

---

## Installation

```bash
# 1. Optional: compile the zero-dependency pure-safe-Rust accelerator
cargo build --release --manifest-path rust/Cargo.toml

# 2. Install pause-effect (Python 3.10+, zero runtime dependencies)
pip install -e .
```

---

## Python API

```python
from pause_effect import (
    compare_documents,
    compress_context,
    extract_topics,
    profile_cadence,
    render_pause_svg,
    sample_text,
)

doc = sample_text("en")

# 1. Sparse 1/15..1/50 topic extraction + Theme/Rheme polarity
res = extract_topics(doc, top_k=10)
print(res.backend, res.sampling_ratio, [c.term for c in res.concepts[:5]])

# 2. Zero-GPU LLM context & 8k hook skeletonizer
skel = compress_context(doc, target_ratio=0.30, max_chars=8000)
print(skel.compressed_text)

# 3. Prosodic cadence, burstiness & pause-tier Shannon entropy
cadence = profile_cadence(doc)
print(cadence.burstiness, cadence.tier_entropy_bits)

# 4. Sub-millisecond O(k) document similarity for RAG deduplication
sim = compare_documents(doc, "Python supports dynamic typing and C extensions.")
print(sim.cosine_similarity, sim.shared_terms)

# 5. Zero-dependency SVG bar chart
svg = render_pause_svg(doc, top_k=10)
```

---

## Quickstart

See [Architecture](docs/ARCHITECTURE.md) and [Competitive Research](docs/COMPETITIVE_RESEARCH.md).

### CLI & MCP Server (`pause-effect-mcp`)

```bash
pause-effect extract --file README.md --json
pause-effect compress --file README.md --max-chars 8000
pause-effect profile --file README.md --json
pause-effect compare --file-a doc1.md --file-b doc2.md --json
pause-effect svg --file README.md > chart.svg
pause-effect bench --iterations 200 --json
pause-effect mcp   # Stdio JSON-RPC 2.0 MCP server
```

---

## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md), [docs/SPECIFICATION_AND_LIMITATIONS.md](docs/SPECIFICATION_AND_LIMITATIONS.md), and [docs/ARCHITECTURE_AND_RATIONALE.md](docs/ARCHITECTURE_AND_RATIONALE.md) for full formal details.

- **Best Fit:** Technical documentation, markdown specs, long agent logs/tool outputs (`<= 8,000` chars), RAG chunk pre-filtering/deduplication, and prosodic stylometry across `en`, `uk`, `de`, `fr`, `es`.
- **Limitations (Do NOT use alone on):**
  1. Unpunctuated speech-to-text (ASR) transcripts.
  2. Ultra-short single-clause queries (`< 25` tokens).
  3. Dense symbolic math or minified JS/JSON.
  4. Adversarial punctuation stuffing without upstream taint filtering.
  5. Semantic negation/sarcasm detection or exact mid-clause rare-word recall (pair with FTS5/BM25).

## When NOT to Use

Do **not** apply prosodic compression or cadence profiling to machine-wire formats (JSON-RPC, Protobuf, SQL DDL, binary frames, or cryptographic hashes).

## Competitive Comparison Matrix

| Capability | `pause-effect` | Heavy Framework | Manual Scripts |
| :--- | :--- | :--- | :--- |
| Runtime dependencies | `0` (pure stdlib) | Heavy transitive tree | Ad-hoc |
| Determinism & repeatability | Deterministic / reproducible | Nondeterministic / config-heavy | Fragile |
| Safety & validation | Strict contracts + fallback | Partial | None |
| Native acceleration | Optional `#![forbid(unsafe_code)]` Rust | Rarely | None |
| Documentation standard | Reader-first (`ARCHITECTURE` + `COMPETITIVE_RESEARCH`) | Varies | Minimal |

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the dual-plane pipeline and [docs/COMPETITIVE_RESEARCH.md](docs/COMPETITIVE_RESEARCH.md) for the comparison matrix against LLMLingua, YAKE, and TextRank.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Distributed under the [Apache-2.0 License](LICENSE). See [NOTICE](NOTICE).
