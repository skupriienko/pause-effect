# Architecture & Engineering Rationale (`pause-effect` v2.0.0)

## 1. CS / OS / Protocol Fundamentals
Human discourse and Transformer attention heads concentrate summary representations at **clause and sentence boundaries** (punctuation sinks and heading/definitional anchors). Scanning only the tokens directly preceding verified orthographic pauses reduces lexical inspection from $O(N)$ dense NLP/LLM perplexity passes to a single $O(N)$ finite-state pass yielding $K \ll N$ (`~1/15..1/50`) high-salience anchors, which are serialized over standard JSON-RPC 2.0 (`MCP 2024-11-05`) or returned as frozen Python dataclasses.

## 2. Threat Model / Failure Mode
- **2020 Prototype Fragility:** Running `nltk.download()` at import time breaks air-gapped environments, leaks GUI windows (`plt.show()`), and fails on URLs, SemVer (`v2.0.0`), decimals (`3.14`), and abbreviations (`e.g.`, `м.`).
- **Path Traversal (`CWE-22`) & Context Bloat (`DOU-62577`):** Unchecked `--file` CLI arguments allow arbitrary filesystem reads, while uncompressed payloads exceed 8,000-character agent hook limits.

## 3. Engineering Trade-off & Design Choice
- **Zero-Dependency Python + Optional Pure-Safe-Rust Worker (`pause-effect-rs --worker`):** Rejected heavy `nltk`/`spacy`/`torch`/`pyo3` dependencies so `pause-effect` installs in `<1s` with `dependencies = []`, while `rust_core/worker.py` communicates with `pause-effect-rs --worker` over binary-framed `stdio` for native UTF-8 speed without unsafe FFI pointers or PyO3 ABI coupling.
- **Exact Rust/Python Fingerprint Parity:** Native Rust performs the $O(N)$ character scan and returns anchors JSON; Python performs $O(K)$ aggregation and SHA-256 fingerprinting so both backends produce bit-identical `concepts` and `fingerprint_sha256`.
- **SemVer Contract (`2.0.0`):** Breaking upgrade from the 2020 single-script prototype (`pause_effect.py`) to an importable `src/pause_effect/` library, `pause-effect` CLI, and `pause-effect-mcp` server.

## 4. Language Runtime & Stdlib Implementation
- **Python 3.10+ (`src/pause_effect/`):** Uses `enum.StrEnum` (`PauseKind`), `@dataclass(frozen=True, slots=True)` models, persistent `subprocess.Popen` binary-framed IPC guarded by `threading.Lock` + `atexit`, `hashlib.sha256` + 64-bit FNV-1a, and `Path.is_relative_to()` for `CWE-22` containment.
- **Rust 2021 (`rust/src/lib.rs`, `rust/src/main.rs`):** `#![forbid(unsafe_code)]`, zero external crates (`std`-only), safe UTF-8 `char_indices()` iteration, and binary-framed `stdio` worker loop.

## 5. SDK / Package Use Cases & Edge Cases
- **Use Cases:** AI context compression (`compress_context` under `max_chars=8000`), RAG pre-filtering (`compare_documents`), prosodic cadence/burstiness profiling (`profile_cadence`), and Stdio MCP tool serving (`pause-effect mcp`).
- **Edge Cases Handled:** Empty/whitespace/emoji-only strings, URLs/emails (`https://www.python.org/`, `ops@example.com`), floats/SemVer (`3.14`, `v2.0.0`), thousands (`1,000,000`), timestamps (`12:30:00`), `std::vector`, English/Ukrainian abbreviations (`Dr.`, `U.S.A.`, `м.`, `вул.`, `проф.`), and multi-byte UTF-8 Cyrillic boundaries in Rust.
