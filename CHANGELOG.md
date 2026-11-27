# Changelog

## [2.0.0] - 2026-11-27

### Added
- Complete library package (`src/pause_effect/`) with zero runtime dependencies (`dependencies = []`).
- 6-tier weighted prosodic pause taxonomy (`HEADING`, `DEFINITIONAL`, `TERMINAL`, `SEMICOLON_DASH`, `CLAUSE_COMMA`, `PARENTHETICAL_QUOTE`) with Theme–Rheme polarity and multi-word compound phrase extraction.
- State-machine false-pause disambiguator protecting URLs, emails, decimals, SemVer (`v2.0.0`), thousands separators, timestamps, `::` scope operators, file extensions, and English/Ukrainian abbreviations.
- Zero-GPU AI context skeletonizer (`compress_context`), prosodic cadence & burstiness profiler (`profile_cadence`), $O(k)$ document similarity (`compare_documents`), and zero-dependency SVG chart generator (`render_pause_svg`).
- Multilingual Unicode support (`en`, `uk`, `de`, `fr`, `es`) with built-in stopword tables and script/language auto-detection.
- Zero-dependency Rust 2021 accelerator (`rust/`) exposing C-ABI `pause_effect_scan_json` loaded in-process via `ctypes.CDLL`, plus standalone `pause-effect-rs` binary.
- CLI (`pause-effect`) with CWE-22 path containment and Stdio JSON-RPC 2.0 MCP server (`pause-effect mcp`).

### Changed
- Replaced the 2020 single-script prototype (`pause_effect.py` with import-time `nltk.download()` and `plt.show()`) with a modular, strictly typed (`mypy --strict`) library and archived legacy PNGs under `docs/assets/`.

## [0.1.0] - 2020-10-12
- Initial proof-of-concept `pause_effect.py` demonstrating sparse `1/30..1/50` topic extraction via punctuation-preceding words.
