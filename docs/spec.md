# Pause-Effect Technical Specification (`docs/spec.md`)

**Package Version:** `2.0.2`

## 1. Overview

`pause-effect` is a zero-dependency prosodic and orthographic pause-boundary sparse topic extractor, zero-GPU context skeletonizer, and cadence profiler with an optional Pure Safe Rust (`#![forbid(unsafe_code)]`) accelerator. It extracts focal concepts by scanning only the `2%–8%` (`1/15` to `1/50`) of tokens anchored immediately before verified pause boundaries.

## 2. Linguistic & Algorithmic Model (`engine.py`, `models.py`)

- **6-Tier Pause Taxonomy (`PauseKind`, `PAUSE_WEIGHTS`):**
  - `HEADING` (`3.0`), `DEFINITIONAL` (`2.4`), `TERMINAL` (`2.0`), `SEMICOLON_DASH` (`1.6`), `CLAUSE_COMMA` (`1.2`), `PARENTHETICAL_QUOTE` (`1.1`).
- **Theme–Rheme Polarity (`PAUSE_POLARITY`):** Weights boundary-adjacent nouns and multi-word compound phrases up to `max_phrase_words`.
- **False-Pause Disambiguator:** Finite-state guard protecting URLs, emails, decimals, SemVer (`v2.0.0`), thousands commas (`1,000`), timestamps (`12:30:00`), `::` scope operators, file extensions, and English/Ukrainian abbreviations.
- **Multilingual Stopwords (`stopwords.py`):** Built-in support for `en`, `uk`, `de`, `fr`, `es` with script/language auto-detection.

## 3. Public Python API (`__init__.py`)

- `extract_topics(text, ...)` -> `PauseExtractionResult` (focal `ConceptScore` items and `PauseAnchor` positions)
- `compress_context(text, max_chars=...)` -> `CompressedSkeleton` (zero-GPU prompt/hook skeletonizer targeting `<= 8000` chars)
- `profile_cadence(text, ...)` -> `CadenceProfile` (burstiness and pause-tier Shannon entropy)
- `compare_documents(text_a, text_b, ...)` -> `SimilarityResult` ($O(k)$ sparse concept overlap)
- `render_pause_svg(result, ...)` (zero-dependency SVG bar chart)
- `sample_text()`

## 4. Architecture & Tooling

- **Pure Safe Rust Accelerator (`rust/`):** `#![forbid(unsafe_code)]` Rust 2021 crate exposing C-ABI `pause_effect_scan_json` (loaded via `ctypes.CDLL` in `accel.py`) and persistent worker `pause-effect-rs --worker` (`rust_core/worker.py`), with automatic pure-Python fallback (`has_rust_backend()`).
- **CLI & MCP:** `pause-effect` CLI (`extract`, `compress`, `profile`, `compare`, `svg`, `bench`, `mcp`) with CWE-22 path containment, and Stdio JSON-RPC 2.0 MCP server (`pause-effect mcp`).
