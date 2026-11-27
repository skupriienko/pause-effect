# Pause-Effect v2.0.0 Formal Specification & Limitations

## 1. Theoretical Foundation & 6-Tier Pause Grammar

Natural language places focal, high-entropy concepts immediately prior to **prosodic and orthographic pause boundaries** (Halliday's *Theme–Rheme* information structure and Quirk's *End-Focus Principle*; echoed in Transformer mechanistic interpretability where punctuation tokens act as clause-summary attention anchors).

`pause-effect` defines a deterministic **6-tier weighted pause taxonomy**:

| Tier (`PauseKind`) | Orthographic Triggers | Weight | Polarity |
| :--- | :--- | :---: | :--- |
| `HEADING` | Markdown `#` headings / section titles | `3.0` | `theme` |
| `DEFINITIONAL` | `:` followed by whitespace / EOL | `2.4` | `theme` |
| `TERMINAL` | `.` `!` `?` `…` `。` `！` `？` | `2.0` | `rheme` |
| `SEMICOLON_DASH` | `;`, `—`, spaced `–` | `1.6` | `rheme` |
| `CLAUSE_COMMA` | `,`, `，`, `、` | `1.2` | `rheme` |
| `PARENTHETICAL_QUOTE` | `)`, `]`, `}`, `"`, `”`, `»` | `1.1` | `modifier` |

## 2. False-Pause Disambiguation State Machine

A naive regex (`(?=[,\.!\?:;\"—]+)`) fails on real-world technical text. Both the Python (`engine.py`) and Rust (`rust/src/lib.rs`) scanners enforce identical disambiguation guards:
1. **Protected Spans:** URLs (`http://`, `https://`, `www.`) and email addresses (`user@domain.tld`) are skipped atomically.
2. **Numeric & Version Guards:** Decimals (`3.14`), SemVer (`v2.0.0`), thousands separators (`1,000,000`), and timestamps (`12:30:00`) do not fire pauses.
3. **Code & File Extensions:** Scope operators (`::`) and periods immediately followed by alphanumerics (`pause_effect.py`) do not fire pauses.
4. **Abbreviation & Initials Guards:** Known multilingual abbreviations (`e.g.`, `i.e.`, `etc.`, `vs.`, `Dr.`, `Mr.`, `Inc.`, `U.S.A.`, Ukrainian `м.`, `вул.`, `ім.`, `т.д.`, `т.ін.`, `р.`, `рр.`, `ст.`, `проф.`) and single-letter initials followed by space are suppressed.

## 3. Complexity & Algorithmic Bounds

- **Time Complexity:** $O(N)$ single pass over UTF-8 characters (`N = len(text)`), followed by $O(K \log K)$ aggregation where $K \approx N/15 \dots N/50$ is the number of pause anchors.
- **Space Complexity:** $O(K)$ for anchor storage, zero GPU VRAM, zero model weights.

## 4. Scope of Application

`pause-effect` excels at:
- **Zero-GPU LLM Context & Hook Skeletonization (`compress_context`):** Compressing long logs, docs, and RAG chunks under strict character budgets (e.g., 8,000-char CLI hook limits) while preserving `#` headings and `Theme:` definitions.
- **Ultra-Fast Sparse Topic Fingerprinting (`extract_topics`):** Extracting topical keywords, multi-word noun phrases, and FNV-1a/SHA-256 fingerprints while inspecting only ~2–8% of tokens.
- **RAG Pre-Indexing & Deduplication (`compare_documents`):** $O(K)$ cosine/Jaccard similarity over pause-anchor vectors before invoking expensive embedding models.
- **Prosodic Cadence & Stylometry (`profile_cadence`):** Measuring clause-length burstiness and pause-tier Shannon entropy.

## 5. Fundamental Limitations (When NOT to Use Alone)

1. **Unpunctuated ASR / Raw Stream Transcripts:** Speech-to-text streams lacking punctuation have few orthographic pauses; run punctuation restoration first.
2. **Ultra-Short Single-Clause Queries (`< 25` tokens):** A 5-word chat prompt may contain 0–1 pauses, yielding insufficient sparse signal.
3. **Dense Symbolic Math or Minified Code:** Minified JS/JSON or LaTeX equations use `,`, `;`, `:` for syntax rather than human prosody.
4. **Adversarial Punctuation Stuffing:** Untrusted input deliberately padded with `,` or `.` after noise words can inflate anchor counts; pair with `platform` taint quarantine when ingesting untrusted web text.
5. **Semantic Negation & Sarcasm:** `pause-effect` is lexical/structural; it identifies *what* is emphasized at clause boundaries, not *whether* a statement is negated or ironic.
6. **Non-Spaced CJK Word Segmentation:** While `。！？，、` are recognized as pause boundaries, left-window multi-word splitting assumes whitespace-delimited tokens unless pre-segmented.
7. **Not a Replacement for Full-Text Search:** When exact rare-word recall inside mid-clause positions is required, pair `pause-effect` with BM25/FTS5 indexing.
