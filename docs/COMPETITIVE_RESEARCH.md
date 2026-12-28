# Competitive Research: `pause-effect`

## Executive Summary

Prompt compression and discourse segmentation are dominated by **GPU-bound small-LM perplexity compressors** (Selective Context, LLMLingua, LongLLMLingua) and **neural/multimodal acoustic segmenters** (ProsodyLM-style encoders, Interspeech/ICMR models). Those systems deliver strong semantic fidelity on natural-language QA benchmarks but require model weights, GPU/inference latency, and non-trivial dependency trees. `pause-effect` targets the opposite Pareto frontier: **zero-GPU, zero-weight, `O(N)` orthographic pause-boundary topic extraction** tailored to compress long agent outputs under strict 8,000-character hook limits with instant cold starts and Pure Safe Rust acceleration.

## Key Research Findings (Cited)

1. **Selective Context introduced self-information token pruning.** Li et al. (arXiv:2304.12032, Apr 2023) used a small language model to compute token perplexity/self-information and drop predictable, redundant lexical units ([arXiv:2304.12032](https://arxiv.org/abs/2304.12032)).
2. **LLMLingua (EMNLP 2023) popularized coarse-to-fine budget-controlled compression.** Microsoft Research's Jiang et al. (arXiv:2310.05736) added a budget controller, iterative token-level compression, and distribution alignment—achieving up to 20x prompt compression across GSM8K, BBH, ShareGPT, and ArXiv tasks ([arXiv:2310.05736](https://arxiv.org/abs/2310.05736), [llmlingua.com](https://llmlingua.com/)).
3. **LongLLMLingua (ACL 2024) solved question-aware long-context compression.** Jiang et al. (arXiv:2310.06839) added question-aware filtering and document reordering to mitigate "lost in the middle" position bias, boosting NaturalQuestions accuracy by up to 21.4% with ~4x fewer tokens and cutting LooGLE cost by up to 94% ([arXiv:2310.06839](https://arxiv.org/abs/2310.06839)).
4. **Silent pauses and pre-boundary lengthening reliably mark discourse boundaries.** Biron et al. (*PLOS ONE*, 2021, DOI `10.1371/journal.pone.0250969`) demonstrated unsupervised automatic detection of prosodic phrase boundaries using speech-rate discontinuities and silent pauses ([doi:10.1371/journal.pone.0250969](https://doi.org/10.1371/journal.pone.0250969)).
5. **Prosodic features improve syntactic segmentation and parsing.** Nielsen, Steedman, and Goldwater (*Interspeech 2023*, DOI `10.21437/Interspeech.2023-952`) showed that acoustic/prosodic cues significantly improve sentence-like unit segmentation and parsing in unsegmented dialog ([doi:10.21437/Interspeech.2023-952](https://doi.org/10.21437/Interspeech.2023-952)).
6. **Recent discourse & multimodal topic segmentation studies confirm the link between pauses and macro-topics.** Prévot & Muller (*Dialogue & Discourse*, 2025, DOI `10.5210/dad.2025.202`) analyzed LLM supervision and pause alignment for Elementary Discourse Units, while Ghinassi et al. (*ICMR '23*, DOI `10.1145/3591106.3592270`) evaluated multimodal neural encoders for podcast topic boundaries ([doi:10.5210/dad.2025.202](https://doi.org/10.5210/dad.2025.202), [doi:10.1145/3591106.3592270](https://doi.org/10.1145/3591106.3592270)).

## Competitor Profiles

### 1. LLMLingua & LongLLMLingua (`microsoft/LLMLingua`)
- **Architecture:** Small causal/encoder LM (e.g., GPT-2, LLaMA-7B, or XLM-RoBERTa variants) scoring perplexity with coarse-to-fine budget control and question-aware reordering.
- **Strengths:** State-of-the-art QA retention on LongBench, ZeroSCROLLS, NaturalQuestions, MuSiQue, and LooGLE; cuts end-to-end LLM latency by 1.4x–2.6x at 2x–6x compression.
- **Limitations:** Requires PyTorch, Hugging Face model weights, and GPU/high-CPU inference; impractical inside lightweight zero-dep CLI hooks or air-gapped Stdio MCP servers.

### 2. Selective Context (`arXiv:2304.12032`)
- **Architecture:** Token-level self-information scoring via a small pretrained LM.
- **Strengths:** Conceptual baseline for perplexity-based lexical pruning without task-specific fine-tuning.
- **Limitations:** Not question-aware, sensitive to distribution mismatch between small and large LMs, and still requires model weight loading.

### 3. Neural Acoustic/Prosodic Segmenters (`Interspeech 2023`, `ICMR '23`, `PLOS ONE 2021`)
- **Architecture:** Unsupervised acoustic-prosodic detectors and pretrained multimodal neural encoders operating on raw speech waveforms and transcripts.
- **Strengths:** Captures real acoustic duration, fundamental frequency ($F_0$), and pre-boundary lengthening directly from spoken audio.
- **Limitations:** Requires audio input streams and heavy acoustic feature extraction; not applicable to pure text/Markdown/log compression in coding agents.

### 4. Naive Character Truncation (`text[:8000]`)
- **Architecture:** Hard slice at the hook character limit.
- **Strengths:** Zero latency, zero dependencies.
- **Limitations:** Silently destroys the entire tail of long documents, logs, and reports, causing severe agent blind spots.

## Competitive Comparison Matrix

| Dimension | `pause-effect` | LongLLMLingua | LLMLingua | Selective Context | Acoustic Segmenters | Naive Truncation (`[:8k]`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **GPU / Model Weights Required** | **None (0)** | Yes (LM) | Yes (LM) | Yes (LM) | Usually (Audio/NN) | None |
| **Runtime Dependencies** | `dependencies = []` | PyTorch/HF | PyTorch/HF | PyTorch/HF | Audio/ML stack | None |
| **Time Complexity** | `O(N)` scan / `O(k)` cmp | Transformer pass | Transformer pass | Transformer pass | Audio + NN pass | `O(1)` slice |
| **Cold Start Latency** | Instant | Seconds (weight load) | Seconds | Seconds | Seconds | Instant |
| **Tail Preservation (8k Hook)** | **Full-doc sparse topics** | Good (question-aware) | Good | Moderate | N/A | **Drops tail** |
| **Question-Aware Reranking** | No | **Yes** | Limited | No | No | No |
| **False-Pause Immunity (URLs/Semver)** | **Built-in FSM** | LM-implicit | LM-implicit | LM-implicit | N/A | None |
| **Stdio MCP Tooling** | Built-in | Custom wrapper | Custom wrapper | Custom wrapper | No | N/A |
| **Pure Safe Rust Acceleration** | Yes (`forbid(unsafe_code)`) | No | No | No | Rare | N/A |

## When Competitors Are Strictly Superior

- **Choose LongLLMLingua** when you have GPU budget and a specific downstream user question over 10k+ token multi-document QA corpora (NaturalQuestions, LongBench, LooGLE) where question-aware reranking materially boosts answer accuracy.
- **Choose LLMLingua / Selective Context** for general offline prompt compression of in-context learning demonstrations and Chain-of-Thought exemplars when PyTorch and model weights are already deployed.
- **Choose acoustic/multimodal segmenters** (`PLOS ONE 2021`, `Interspeech 2023`, `ICMR '23`) when processing raw spoken audio or podcast waveforms where real acoustic pause duration and $F_0$ contours exist.
- **Choose full-text retrieval (BM25 / FTS5 / vector search)** when you need verbatim recall of arbitrary facts rather than a sparse focal-topic skeleton.

## Verified Primary Sources

1. Selective Context — Li et al. (2023): https://arxiv.org/abs/2304.12032
2. LLMLingua — Jiang et al. (EMNLP 2023): https://arxiv.org/abs/2310.05736
3. LongLLMLingua — Jiang et al. (ACL 2024): https://arxiv.org/abs/2310.06839
4. LLMLingua project documentation: https://llmlingua.com/
5. Automatic detection of prosodic boundaries in spontaneous speech — Biron et al. (*PLOS ONE*, 2021): https://doi.org/10.1371/journal.pone.0250969
6. Prosodic features improve sentence segmentation and parsing in English — Nielsen, Steedman, Goldwater (*Interspeech 2023*): https://doi.org/10.21437/Interspeech.2023-952
7. Multimodal Topic Segmentation of Podcast Shows — Ghinassi et al. (*ICMR '23*): https://doi.org/10.1145/3591106.3592270
8. A few shades of supervision for discourse segmentation — Prévot & Muller (*Dialogue & Discourse*, 2025): https://doi.org/10.5210/dad.2025.202
9. `modelcontextprotocol/python-sdk` (MCP transport reference): https://github.com/modelcontextprotocol/python-sdk

## Evaluation & Adoption Rubric

| Criterion | Question to Ask Before Adopting `pause-effect` | Target Answer |
| :--- | :--- | :--- |
| **Hook Limit Constraint** | Are tool outputs silently truncated at ~8,000 characters? | Yes — sparse skeleton keeps full-doc coverage |
| **Zero-GPU Environment** | Must compression run on CI runners or laptops without GPUs? | Yes — zero weights, zero PyTorch |
| **Question-Aware QA** | Do you need query-conditioned document reranking? | No — use LongLLMLingua instead |
| **Document Comparison** | Do you compare many docs in `O(k)` over focal topics? | Yes — operates on 2%–8% sparse tokens |

## Recommended Integration Pattern

1. Use `pause-effect` as the **Layer-0 zero-cost hook compressor** for long CLI logs, specs, and MCP tool responses before they hit host truncation limits.
2. Pair with **SQLite FTS5 / BM25** when an agent needs to drill back into an exact paragraph identified by the sparse topic skeleton.
3. Reserve **LongLLMLingua** for heavy GPU-backed offline RAG pipelines where question-aware perplexity compression justifies model latency.

## Detailed Positioning Notes: `pause-effect` vs. Neural Compressors

### The Hook-Limit Problem in Local AI Coding Agents
Many agent hosts enforce strict ~8,000-character limits on CLI hook outputs, tool logs, and session-context injections. Naive slicing (`text[:8000]`) preserves the header and drops the entire tail of long logs, specs, or reports—often hiding the exact failure or conclusion at the bottom. On the other hand, running a PyTorch perplexity model (LLMLingua / LongLLMLingua) inside every CLI hook adds gigabytes of dependencies and seconds of cold-start latency.

### Why Orthographic Pause Boundaries Work as a Zero-GPU Proxy
Peer-reviewed speech and discourse research (`PLOS ONE 2021`, `Interspeech 2023`, `ICMR '23`, `Dialogue & Discourse 2025`) consistently finds that speakers and writers place high-information focal units adjacent to prosodic and structural boundaries. In written technical text, punctuation marks and Markdown headings act as lightweight orthographic proxies for those pauses. Scanning them in a single `O(N)` finite-state pass yields a deterministic, tail-preserving topic skeleton in microseconds with zero GPU overhead.

### Benchmark Context (Primary Literature)
| Method | Primary Metric Reported | Source | Compute Requirement |
| :--- | :--- | :--- | :--- |
| **Selective Context** | Token self-information pruning | `arXiv:2304.12032` (2023) | Small LM / GPU |
| **LLMLingua** | Up to 20x prompt compression | `arXiv:2310.05736` (EMNLP 2023) | Small LM / GPU |
| **LongLLMLingua** | +21.4% NQ accuracy at ~4x fewer tokens; up to 94% LooGLE cost cut | `arXiv:2310.06839` (ACL 2024) | Small LM / GPU |
| **`pause-effect`** | 2%–8% sparse topic retention (`1/15..1/50`) under 8k chars | Repo `pyproject.toml` & tests | **CPU only, 0 weights** |

### Open Questions & Future Evaluation
1. **Retrieval Complementarity:** Measuring recall when pairing a `pause-effect` Layer-0 skeleton with BM25/FTS5 drill-down on long technical logs.
2. **Domain Calibration:** Tuning false-pause immunity rules for dense stack traces, JSON dumps, and multilingual Markdown docs.
3. **Hybrid Pipelines:** Evaluating `pause-effect` pre-filtering before optional LLMLingua/LongLLMLingua compression on massive multi-document corpora.
4. **Cadence Metrics:** Exploring how punctuation burstiness correlates with document genre (RFCs vs. incident reports vs. meeting notes).
5. **Reproducible Parity:** Maintaining strict Rust (`worker.py`) vs. Python (`fallback.py`) parity via `pytest -W error`, `hypothesis`, and `mutmut`.
6. **Zero-Dep Longevity:** Keeping `dependencies = []` across Python 3.10–3.14 while preserving instant CLI and MCP startup.
7. **Token-Budget Awareness:** Exposing configurable character and approximate-token caps for different agent host limits.
8. **Comparison Benchmarks:** Measuring `O(k)` sparse similarity precision/recall against TF-IDF and MinHash on documentation trees.
9. **MCP Ergonomics:** Ensuring tool output schemas remain compact and directly consumable by coding agents without extra parsing.
10. **Honest Trade-Offs:** Explicitly directing users with GPU budgets and question-aware QA workloads to LongLLMLingua.

## Quick Selection Guide
- **Zero-GPU CLI hook compression under 8,000 characters** -> `pause-effect`
- **GPU-backed question-aware long-context QA compression** -> LongLLMLingua (`arXiv:2310.06839`)
- **Offline ICL / CoT prompt compression with PyTorch available** -> LLMLingua (`arXiv:2310.05736`) or Selective Context (`arXiv:2304.12032`)
- **Spoken audio prosodic boundary detection** -> Acoustic models (`PLOS ONE 2021`, `Interspeech 2023`, `ICMR '23`)
- **Exact verbatim fact retrieval** -> SQLite FTS5 / BM25 / vector search

## Summary of Differentiators
1. **Zero weights, zero GPU:** Pure deterministic `O(N)` lexical/orthographic scanning.
2. **Tail-preserving compression:** Extracts sparse focal topics across the whole document instead of slicing at `[:8000]`.
3. **False-pause immunity:** Protects URLs, decimals, semver tags, and file paths from premature splitting.
4. **Dual-backend parity:** Pure Safe Rust (`#![forbid(unsafe_code)]`) with exact pure-Python fallback.
5. **Agent-native transport:** Built-in Stdio JSON-RPC 2.0 MCP server (`mcp_server.py`).
6. **Verified mutation safety:** `mutmut` directly tests `src/pause_effect/rust_core/fallback.py` and `src/pause_effect/stopwords.py`.
7. **Zero runtime dependencies:** `dependencies = []` across Python 3.10–3.14.
8. **Clear non-goals:** Explicitly defers question-aware reranking and acoustic speech prosody to specialized tools.
9. **Fast `O(k)` comparisons:** Compares documents using compact extracted focal-topic sets.
10. **Strict typing & QA:** `mypy --strict`, `ruff`, `pytest -W error`, and `hypothesis>=6.100.0`.
11. **Open-source license:** Apache-2.0 with `NOTICE`.
12. **Air-gapped safe:** Zero network egress or telemetry.
