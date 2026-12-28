# Architecture: `pause-effect` (v2.0.5)

`pause-effect` extracts sparse prosodic pause-boundary focal topics (`2%–8%` of tokens, `1/15..1/50` compression ratio) and compresses long LLM prompts under strict **8,000-character hook limits** with zero GPUs, zero model weights, and zero external Python runtime dependencies (`dependencies = []`).

## System Pipeline (ASCII Architecture)

```text
+-----------------------------------------------------------------------+
|  Entrypoints: CLI (`pause-effect`) | Python API | Stdio MCP Server    |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 1: O(N) Finite-State Boundary Scanner (`engine.py` / `accel`)  |
|  - Anchors on orthographic pauses: `.`, `,`, `;`, `:`, `!`, `?`, `—`  |
|  - False-pause immunity: URLs, decimals (`3.14`), semver (`v2.0.5`)   |
|  - Filters stopword noise via `stopwords.py`                          |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 2: Dual-Backend Worker (`rust_core/worker.py` | `fallback.py`) |
|  - Pure Safe Rust acceleration (`#![forbid(unsafe_code)]`)            |
|  - Exact-parity pure-Python fallback when native binary is absent     |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
|  Plane 3: Compression & Profiling Outputs (`models.py` / `mcp_server`)|
|  - Sparse focal topic skeleton capped under 8,000-character hook limit|
|  - Cadence burstiness profile & O(k) document comparison metrics      |
+-----------------------------------------------------------------------+
```

## Module Layout & Real Symbols

| Module Path | Responsibility | Key Symbols / Contracts |
| :--- | :--- | :--- |
| `src/pause_effect/cli.py` | CLI entrypoint (`pause-effect`) | `main()` — topic extraction, 8k compression, cadence profiling |
| `src/pause_effect/engine.py` | Core prosodic pause scanner | `O(N)` boundary extraction and false-pause disambiguation |
| `src/pause_effect/accel.py` | Backend dispatch layer | Routes between native Rust worker and pure-Python fallback |
| `src/pause_effect/rust_core/worker.py` | Native worker bridge | Invokes `#![forbid(unsafe_code)]` Rust implementation |
| `src/pause_effect/rust_core/fallback.py` | Pure-Python parity engine | Reference implementation targeted by `mutmut` |
| `src/pause_effect/stopwords.py` | Noise filtering lexicon | Targeted by `mutmut` to prevent silent topic-drop regressions |
| `src/pause_effect/models.py` | Typed data contracts | Structured topic, skeleton, cadence, and comparison models |
| `src/pause_effect/mcp_server.py` | Stdio MCP server | JSON-RPC 2.0 tool interface for AI coding agents |

## Core Correctness Invariants

1. **Zero-GPU & Zero-Weight Execution:** No transformer inference, tokenizer downloads, or GPU allocation—pure deterministic lexical/orthographic scanning.
2. **False-Pause Immunity:** URLs (`https://...`), decimals (`3.14`), file extensions, version strings (`v2.0.5`), and abbreviations must not split clauses prematurely.
3. **8,000-Character Hook Guarantee:** Compressed skeletons respect strict character budgets so AI agent hook payloads are never silently truncated.
4. **Dual-Backend Parity:** `rust_core/worker.py` and `rust_core/fallback.py` produce identical boundary extractions and metrics for the same input.
5. **Single-Pass `O(N)` Complexity:** Runtime scales linearly with document byte length; document comparison runs in `O(k)` over extracted sparse topics.
6. **Zero Runtime Dependencies:** `dependencies = []` in `pyproject.toml`, typed via `py.typed` and `rust_core/py.typed`.

## End-to-End Execution Flow

1. **Ingest:** Accept raw text/Markdown from CLI file/stdin, Python API, or MCP `tools/call`.
2. **Dispatch:** `accel.py` selects the compiled Pure Safe Rust worker if available, otherwise falls back to `rust_core/fallback.py`.
3. **Boundary Detection:** Scan in `O(N)` time for natural orthographic/prosodic pauses while skipping false-pause patterns.
4. **Topic Extraction:** Isolate high-entropy pre-boundary focal tokens and filter noise via `stopwords.py`.
5. **Budget Enforcement:** Pack extracted topics into a structural skeleton bounded below 8,000 characters (or configured target).
6. **Emit:** Return typed `models.py` records, JSON diagnostics, cadence burstiness metrics, or MCP tool output.

## Typing, Quality & Verification Gates

- **Type Checking:** `mypy --strict` (`python_version = "3.10"`, `warn_return_any = true`).
- **Linting & Style:** `ruff` (`line-length = 120`, rules `E, F, W, I, UP, B, SIM, S`).
- **Testing Matrix:** `pytest -W error` across `tests/unit`, `tests/mutation`, property-based (`hypothesis>=6.100.0`), and optional `fuzz_long` fuzzing.
- **Mutation Testing:** `mutmut` directly verifies `src/pause_effect/rust_core/fallback.py` and `src/pause_effect/stopwords.py`.
- **Packaging:** PEP 517/621/639 via `setuptools>=75.0.0`, Python 3.10–3.14 classifiers, Apache-2.0 with `NOTICE`.

## Performance & Resource Profile

| Operation | Complexity | Hardware Requirement | Latency / Throughput |
| :--- | :---: | :---: | :--- |
| Pause-boundary scan | `O(N)` | CPU only (zero GPU) | Linear single-pass (~533+ ops/sec Rust `cdylib` baseline) |
| Context skeleton compression | `O(N)` | CPU only | Deterministic sub-millisecond on typical hook payloads |
| Sparse document comparison | `O(k)` (`k << N`) | CPU only | Operates only on 2%–8% extracted focal tokens |
| Cold start | Constant | No model weights | Instantaneous (zero network/disk weight loading) |

## AIAG-VDA FMEA (Failure Modes & Effects Analysis)

| # | Failure Mode | Effect | S | O | D | RPN | Mitigation |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | Decimal, URL, or semver treated as pause | Fragmented garbage topics | 7 | 3 | 2 | 42 | Explicit false-pause immunity rules + Hypothesis tests |
| 2 | Output exceeds 8,000-character hook limit | Silent truncation in agent host | 8 | 2 | 2 | 32 | Hard character-cap packer before returning skeleton |
| 3 | Rust/Python parity drift | Inconsistent scores across envs | 7 | 2 | 2 | 28 | Shared parity test suite comparing `worker.py` and `fallback.py` |
| 4 | Over-aggressive stopword pruning | Loss of domain focal noun | 6 | 3 | 3 | 54 | `mutmut` coverage on `stopwords.py` |
| 5 | Empty or punctuation-only input | Division by zero in ratios | 6 | 2 | 2 | 24 | Explicit zero-token guard in cadence/compression stats |
| 6 | Non-UTF-8 stdin/file payload | Unhandled decode error | 4 | 3 | 2 | 24 | Strict UTF-8 boundary with clean non-zero exit |
| 7 | Extremely long unpunctuated run-on line | Under-extracted topics | 5 | 3 | 3 | 45 | Fallback newline/heading boundary anchors |

## Security & Operational Boundaries

- **Zero Egress:** Completely offline; safe for proprietary codebases, logs, and internal RFCs.
- **No Dynamic Model Downloads:** Eliminates supply-chain risk from remote Hugging Face weight fetches.
- **Non-Goals:** `pause-effect` is not a neural abstractive summarizer, question-aware reranker (like LongLLMLingua), or acoustic speech-audio prosody extractor.

## False-Pause Disambiguation & Boundary Anchors
- **Strong Stops:** Sentence-ending `.`, `!`, `?` followed by whitespace or EOF.
- **Clause Breaks:** `,`, `;`, `:`, em-dash `—`, and Markdown `#` headings / line breaks.
- **Immune Patterns:** URLs (`https://`, `http://`), numeric decimals (`3.14`), semantic versions (`v2.0.5`), file paths/extensions (`engine.py`), and common abbreviations.
- **Stopword Filtering:** `stopwords.py` strips low-information function words so extracted sparse tokens stay dominated by focal nouns and domain terms.

## Compression & Hook Budget Mechanics
- **Target Compression:** Extracts `2%–8%` of input tokens (`1/15..1/50` ratio) depending on punctuation density.
- **Hard 8,000-Char Cap:** Ensures compressed skeletons fit safely inside strict AI agent hook limits without silent tail truncation.
- **Cadence Profiling:** Reports boundary spacing and burstiness statistics alongside extracted topics.
- **O(k) Comparison:** Compares two documents using their compact extracted topic sets rather than full-text pairwise scanning.
