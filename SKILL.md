---
name: pause-effect
description: Extract sparse prosodic pause-boundary topics (1/15..1/50 tokens), compress long LLM context under 8k char hook limits, profile cadence burstiness, and compare documents in O(k) via Python + Pure-Safe-Rust or MCP.
license: MIT
---

# Pause-Effect Agent Skill (`v2.0.0`)

Use `pause-effect` to extract topical skeletons and compress long texts without GPU/LLM overhead by exploiting **prosodic and orthographic pause boundaries**.

## Quick Commands

- `pause-effect extract --file doc.md --json` — sparse topic extraction + Theme/Rheme polarity
- `pause-effect compress --file doc.md --max-chars 8000` — zero-GPU context skeletonizer
- `pause-effect profile --file doc.md --json` — cadence burstiness & pause-tier entropy
- `pause-effect mcp` — Stdio JSON-RPC 2.0 MCP server (`pause-effect-mcp`)

## When to Use

- Compressing long logs, PR diffs, or RAG chunks under `8,000`-char agent hook limits.
- Pre-filtering or deduplicating documents via `compare_documents()` before embedding calls.
- Measuring prosodic burstiness and clause-length variance with `profile_cadence()`.

## Limitations

- Do not use alone on unpunctuated ASR transcripts, `< 25`-token chat queries, or minified code/math. See `docs/SPECIFICATION_AND_LIMITATIONS.md`.
