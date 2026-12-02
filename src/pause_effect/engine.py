"""Core single-pass state-machine engine for pause-effect v2.0.0."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter, defaultdict
from html import escape

from .models import (
    PAUSE_POLARITY,
    PAUSE_WEIGHTS,
    CadenceProfile,
    CompressedSkeleton,
    ConceptScore,
    PauseAnchor,
    PauseExtractionResult,
    PauseKind,
    SimilarityResult,
)
from .stopwords import ABBREVIATIONS, detect_language, is_stopword

_TOKEN_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)
_URL_EMAIL_RE = re.compile(r"(?:https?://\S+|www\.\S+|\S+@\S+\.\S+)", re.IGNORECASE)

_TERMINAL_CHARS = frozenset({".", "!", "?", "…", "。", "！", "？"})
_COMMA_CHARS = frozenset({",", "，", "、"})
_CLOSING_CHARS = frozenset({")", "]", "}", '"', "”", "»"})

_PYTHON_TUTORIAL_SAMPLE = """
Python is an easy to learn, powerful programming language. It has efficient high-level data structures and a simple but effective approach to object-oriented programming. Python's elegant syntax and dynamic typing, together with its interpreted nature, make it an ideal language for scripting and rapid application development in many areas on most platforms.

The Python interpreter and the extensive standard library are freely available in source or binary form for all major platforms from the Python Web site, https://www.python.org/, and may be freely distributed. The same site also contains distributions of and pointers to many free third party Python modules, programs and tools, and additional documentation.

The Python interpreter is easily extended with new functions and data types implemented in C or C++ (or other languages callable from C). Python is also suitable as an extension language for customizable applications.

This tutorial introduces the reader informally to the basic concepts and features of the Python language and system. It helps to have a Python interpreter handy for hands-on experience, but all examples are self-contained, so the tutorial can be read off-line as well.

For a description of standard objects and modules, see The Python Standard Library. The Python Language Reference gives a more formal definition of the language. To write extensions in C or C++, read Extending and Embedding the Python Interpreter and Python/C API Reference Manual. There are also several books covering Python in depth.

This tutorial does not attempt to be comprehensive and cover every single feature, or even every commonly used feature. Instead, it introduces many of Python's most noteworthy features, and will give you a good idea of the language's flavor and style. After reading it, you will be able to read and write Python modules and programs, and you will be ready to learn more about the various Python library modules described in The Python Standard Library.
""".strip()


def sample_text(language: str = "en") -> str:
    """Return canonical sample text for demonstrations and benchmarks."""
    if language == "uk":
        return (
            "# Архітектура розрідженого контексту\n"
            "Ефект паузи: ключові поняття групуються на межах просодичних пауз.\n"
            "Замість повного сканування корпусу, система аналізує 1/30 токенів; "
            "це забезпечує миттєве виділення теми (без нейромережевих витрат)."
        )
    return _PYTHON_TUTORIAL_SAMPLE


def fnv1a_64(data: bytes) -> int:
    """Deterministic 64-bit FNV-1a hash."""
    h = 0xCBF29CE484222325
    for byte in data:
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch in ("_", "'", "’", "-")


def _is_inside_protected_span(text: str, idx: int, protected: list[tuple[int, int]]) -> bool:
    return any(start <= idx < end for start, end in protected)


def _is_false_pause(text: str, idx: int, token: str, protected: list[tuple[int, int]]) -> bool:
    if _is_inside_protected_span(text, idx, protected):
        return True
    ch = text[idx]
    prev_ch = text[idx - 1] if idx > 0 else ""
    next_ch = text[idx + 1] if idx + 1 < len(text) else ""

    if ch in (".", ",", ":") and prev_ch.isdigit() and next_ch.isdigit():
        return True
    if ch == ":" and (prev_ch == ":" or next_ch == ":"):
        return True
    if ch == "." and next_ch.isalnum():
        return True
    if ch == "." and token.lower() in ABBREVIATIONS:
        return True
    return bool(ch == "." and len(token) == 1 and token.isalpha() and next_ch == " ")


def _classify_pause(text: str, idx: int) -> PauseKind | None:
    ch = text[idx]
    next_ch = text[idx + 1] if idx + 1 < len(text) else ""
    if ch == ":" and next_ch in (" ", "\t", "\n", "\r", ""):
        return PauseKind.DEFINITIONAL
    if ch in _TERMINAL_CHARS:
        return PauseKind.TERMINAL
    if ch in (";", "—") or (ch == "–" and (idx == 0 or text[idx - 1].isspace()) and next_ch.isspace()):
        return PauseKind.SEMICOLON_DASH
    if ch in _COMMA_CHARS:
        return PauseKind.CLAUSE_COMMA
    if ch in _CLOSING_CHARS:
        return PauseKind.PARENTHETICAL_QUOTE
    return None


def _extract_left_phrase(left_tokens: list[str], language: str, max_phrase_words: int) -> tuple[str, str] | None:
    if not left_tokens:
        return None
    head = left_tokens[-1].lower()
    if len(head) <= 1 or head.isdigit() or is_stopword(head, language):
        return None

    phrase_parts = [head]
    for prev in reversed(left_tokens[:-1]):
        if len(phrase_parts) >= max_phrase_words:
            break
        norm = prev.lower()
        if len(norm) <= 1 or norm.isdigit() or is_stopword(norm, language):
            break
        phrase_parts.append(norm)
    phrase_parts.reverse()
    return head, " ".join(phrase_parts)


def scan_pauses_python(
    text: str,
    *,
    language: str = "auto",
    max_phrase_words: int = 3,
) -> tuple[str, int, list[PauseAnchor]]:
    """Single-pass Python prosodic & orthographic pause scanner."""
    resolved_lang = detect_language(text) if language == "auto" else language
    if not text or not text.strip():
        return resolved_lang, 0, []

    protected = [(m.start(), m.end()) for m in _URL_EMAIL_RE.finditer(text)]
    all_tokens = _TOKEN_RE.findall(text)
    total_tokens = len(all_tokens)
    text_len = max(len(text), 1)

    anchors: list[PauseAnchor] = []
    seen_offsets: set[int] = set()

    # Line-level structural anchors: HEADING (# ...) and DEFINITIONAL (Term: ...)
    offset = 0
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        lead_ws = len(line) - len(stripped)
        if stripped.startswith("#"):
            heading_body = stripped.lstrip("#").strip()
            h_tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(heading_body)]
            clean_h = [t for t in h_tokens if len(t) > 1 and not is_stopword(t, resolved_lang)]
            if clean_h:
                phrase = " ".join(clean_h[:max_phrase_words])
                pos = offset + lead_ws
                seen_offsets.add(pos)
                anchors.append(
                    PauseAnchor(
                        token=clean_h[-1],
                        phrase=phrase,
                        kind=PauseKind.HEADING,
                        weight=PAUSE_WEIGHTS[PauseKind.HEADING],
                        polarity=PAUSE_POLARITY[PauseKind.HEADING],
                        position_ratio=pos / text_len,
                        char_offset=pos,
                    )
                )
        offset += len(line)

    # Character-level state machine across text
    clause_tokens: list[str] = []
    current_token: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if _is_word_char(ch) and not _is_inside_protected_span(text, i, protected):
            current_token.append(ch)
            i += 1
            continue

        if current_token:
            tok_str = "".join(current_token)
            # Keep dotted abbreviations like U.S.A. or e.g. intact when followed by .<letter>
            if ch == "." and i + 1 < n and text[i + 1].isalpha() and len(tok_str) <= 3:
                current_token.append(ch)
                i += 1
                continue
            clause_tokens.append(tok_str)
            current_token.clear()

        kind = _classify_pause(text, i)
        if kind is not None and clause_tokens:
            last_tok = clause_tokens[-1]
            if not _is_false_pause(text, i, last_tok, protected):
                extracted = _extract_left_phrase(clause_tokens, resolved_lang, max_phrase_words)
                if extracted is not None and i not in seen_offsets:
                    head, phrase = extracted
                    anchors.append(
                        PauseAnchor(
                            token=head,
                            phrase=phrase,
                            kind=kind,
                            weight=PAUSE_WEIGHTS[kind],
                            polarity=PAUSE_POLARITY[kind],
                            position_ratio=i / text_len,
                            char_offset=i,
                        )
                    )
                clause_tokens.clear()
        elif ch == "\n":
            clause_tokens.clear()
        i += 1

    return resolved_lang, total_tokens, anchors


def aggregate_concepts(
    anchors: list[PauseAnchor],
    *,
    language: str,
    backend: str,
    total_tokens: int,
    top_k: int = 15,
) -> PauseExtractionResult:
    """Aggregate pause anchors into ranked concepts, themes/rhemes, and deterministic fingerprints."""
    term_weights: dict[str, float] = defaultdict(float)
    term_counts: Counter[str] = Counter()
    term_kinds: dict[str, Counter[PauseKind]] = defaultdict(Counter)
    term_polarity: dict[str, str] = {}
    themes: list[str] = []
    rhemes: list[str] = []

    for anchor in anchors:
        pos_boost = 1.15 if (anchor.position_ratio <= 0.15 or anchor.position_ratio >= 0.85) else 1.0
        weighted = anchor.weight * pos_boost

        # Record head unigram and compound phrase (if multi-word)
        candidates = [anchor.token]
        if anchor.phrase != anchor.token:
            candidates.append(anchor.phrase)

        for cand in candidates:
            specificity = 1.25 if " " in cand else 1.0
            term_weights[cand] += weighted * specificity
            term_counts[cand] += 1
            term_kinds[cand][anchor.kind] += 1
            if cand not in term_polarity:
                term_polarity[cand] = anchor.polarity

        if anchor.polarity == "theme" and anchor.phrase not in themes:
            themes.append(anchor.phrase)
        elif anchor.polarity == "rheme" and anchor.phrase not in rhemes:
            rhemes.append(anchor.phrase)

    concepts: list[ConceptScore] = []
    for term, raw_weight in term_weights.items():
        sublinear_score = 1.0 + math.log(max(raw_weight, 1e-9))
        dominant_kind = term_kinds[term].most_common(1)[0][0]
        concepts.append(
            ConceptScore(
                term=term,
                score=sublinear_score,
                occurrences=term_counts[term],
                dominant_kind=dominant_kind,
                polarity=term_polarity[term],
            )
        )

    concepts.sort(key=lambda c: (-c.score, -c.occurrences, c.term))
    top_concepts = concepts[:top_k]

    sig_payload = "|".join(f"{a.kind}:{a.phrase}" for a in anchors).encode("utf-8")
    fp_fnv = fnv1a_64(sig_payload)
    fp_sha = hashlib.sha256(sig_payload).hexdigest()
    sampling_ratio = (len(anchors) / total_tokens) if total_tokens > 0 else 0.0

    return PauseExtractionResult(
        language=language,
        backend=backend,
        total_tokens=total_tokens,
        anchors_count=len(anchors),
        sampling_ratio=sampling_ratio,
        concepts=top_concepts,
        themes=themes[:top_k],
        rhemes=rhemes[:top_k],
        anchors=anchors,
        fingerprint_fnv1a64=fp_fnv,
        fingerprint_sha256=fp_sha,
    )


def extract_topics(
    text: str,
    *,
    language: str = "auto",
    top_k: int = 15,
    max_phrase_words: int = 3,
    use_rust: bool = True,
) -> PauseExtractionResult:
    """Extract sparse prosodic pause topics using the pure-safe-Rust accelerator when available."""
    if use_rust:
        from .accel import extract_topics_rust, has_rust_backend

        if has_rust_backend():
            return extract_topics_rust(
                text,
                language=language,
                top_k=top_k,
                max_phrase_words=max_phrase_words,
            )

    resolved_lang, total_tokens, anchors = scan_pauses_python(
        text, language=language, max_phrase_words=max_phrase_words
    )
    return aggregate_concepts(
        anchors,
        language=resolved_lang,
        backend="python",
        total_tokens=total_tokens,
        top_k=top_k,
    )


def _split_segments(text: str) -> list[str]:
    segments: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            segments.append(line)
            continue
        parts = re.split(r"(?<=[.!?])\s+", line)
        segments.extend(p.strip() for p in parts if p.strip())
    return segments


def compress_context(
    text: str,
    *,
    target_ratio: float = 0.25,
    max_chars: int = 8000,
    language: str = "auto",
    use_rust: bool = True,
) -> CompressedSkeleton:
    """Zero-GPU prosodic skeletonizer for LLM context & 8k hook budget compression."""
    if not text or not text.strip():
        return CompressedSkeleton(0, 0, 0.0, 0, 0, "", [])

    extraction = extract_topics(text, language=language, top_k=25, use_rust=use_rust)
    concept_weights = {c.term: c.score for c in extraction.concepts}
    segments = _split_segments(text)
    if not segments:
        return CompressedSkeleton(len(text), 0, 0.0, 0, 0, "", [])

    scored: list[tuple[int, float, bool, str]] = []
    preserved_themes: list[str] = []
    for idx, seg in enumerate(segments):
        is_heading = seg.startswith("#")
        is_definitional = ":" in seg.split(".", 1)[0] and not seg.startswith("http")
        if is_heading or is_definitional:
            preserved_themes.append(seg[:80])
        seg_lower = seg.lower()
        salience = sum(w for term, w in concept_weights.items() if term in seg_lower)
        if is_heading:
            salience += 100.0
        elif is_definitional:
            salience += 50.0
        if idx == 0 or idx == len(segments) - 1:
            salience += 2.0
        scored.append((idx, salience, is_heading or is_definitional, seg))

    budget_chars = min(max_chars, max(120, int(len(text) * max(0.05, min(target_ratio, 1.0)))))
    # Sort by salience descending, then preserve original document order among selected
    ranked = sorted(scored, key=lambda item: (-item[1], item[0]))
    selected_indices: list[int] = []
    running_len = 0
    for idx, _sal, _mandatory, seg in ranked:
        needed = len(seg) + (1 if selected_indices else 0)
        if running_len + needed <= budget_chars or not selected_indices:
            if len(seg) > budget_chars and not selected_indices:
                selected_indices.append(idx)
                running_len = budget_chars
                break
            if running_len + needed <= budget_chars:
                selected_indices.append(idx)
                running_len += needed

    selected_indices.sort()
    out_lines = [segments[i] for i in selected_indices]
    compressed_text = "\n".join(out_lines)[:max_chars]
    return CompressedSkeleton(
        original_chars=len(text),
        compressed_chars=len(compressed_text),
        compression_ratio=(len(compressed_text) / len(text)) if text else 0.0,
        kept_segments=len(selected_indices),
        total_segments=len(segments),
        compressed_text=compressed_text,
        preserved_themes=preserved_themes[:10],
    )


def profile_cadence(text: str, *, language: str = "auto", use_rust: bool = True) -> CadenceProfile:
    """Compute prosodic cadence, clause length burstiness, and pause-tier Shannon entropy."""
    extraction = extract_topics(text, language=language, top_k=20, use_rust=use_rust)
    anchors = extraction.anchors
    pause_count = len(anchors)
    total_tokens = extraction.total_tokens
    if pause_count == 0:
        return CadenceProfile(
            language=extraction.language,
            total_tokens=total_tokens,
            pause_count=0,
            pause_density=0.0,
            clause_len_mean=0.0,
            clause_len_stddev=0.0,
            burstiness=0.0,
            tier_entropy_bits=0.0,
            tier_distribution={},
        )

    sorted_anchors = sorted(anchors, key=lambda a: a.char_offset)
    clause_token_lengths: list[int] = []
    prev_off = 0
    for anchor in sorted_anchors:
        span = text[prev_off : anchor.char_offset]
        tok_len = len(_TOKEN_RE.findall(span))
        if tok_len > 0:
            clause_token_lengths.append(tok_len)
        prev_off = anchor.char_offset + 1

    if not clause_token_lengths:
        clause_token_lengths = [1]

    mean_len = sum(clause_token_lengths) / len(clause_token_lengths)
    variance = sum((x - mean_len) ** 2 for x in clause_token_lengths) / len(clause_token_lengths)
    stddev = math.sqrt(variance)
    burstiness = ((stddev - mean_len) / (stddev + mean_len)) if (stddev + mean_len) > 0 else 0.0

    tier_counts: Counter[str] = Counter(str(a.kind) for a in sorted_anchors)
    entropy = 0.0
    for count in tier_counts.values():
        p = count / pause_count
        if p > 0:
            entropy -= p * math.log2(p)

    return CadenceProfile(
        language=extraction.language,
        total_tokens=total_tokens,
        pause_count=pause_count,
        pause_density=(pause_count / total_tokens) if total_tokens > 0 else 0.0,
        clause_len_mean=mean_len,
        clause_len_stddev=stddev,
        burstiness=burstiness,
        tier_entropy_bits=entropy,
        tier_distribution=dict(sorted(tier_counts.items())),
    )


def compare_documents(
    text_a: str,
    text_b: str,
    *,
    language: str = "auto",
    use_rust: bool = True,
) -> SimilarityResult:
    """Compare two documents in O(k) using weighted pause-concept vectors."""
    ext_a = extract_topics(text_a, language=language, top_k=40, use_rust=use_rust)
    ext_b = extract_topics(text_b, language=language, top_k=40, use_rust=use_rust)

    vec_a = {c.term: c.score for c in ext_a.concepts}
    vec_b = {c.term: c.score for c in ext_b.concepts}
    shared = sorted(set(vec_a) & set(vec_b))
    union_count = len(set(vec_a) | set(vec_b))
    jaccard = (len(shared) / union_count) if union_count > 0 else 0.0

    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        cosine = 0.0
    else:
        dot = sum(vec_a[t] * vec_b[t] for t in shared)
        cosine = dot / (norm_a * norm_b)

    return SimilarityResult(
        cosine_similarity=min(1.0, max(0.0, cosine)),
        jaccard_similarity=jaccard,
        shared_terms=shared,
    )


def render_pause_svg(
    text: str,
    *,
    top_k: int = 15,
    title: str = "Pause-Effect Topical Salience",
    use_rust: bool = True,
) -> str:
    """Generate a zero-dependency responsive SVG bar chart of top pause-anchored concepts."""
    res = extract_topics(text, top_k=top_k, use_rust=use_rust)
    concepts = res.concepts[:top_k]
    width = 760
    row_h = 28
    top_pad = 56
    height = max(140, top_pad + len(concepts) * row_h + 36)
    max_score = max((c.score for c in concepts), default=1.0) or 1.0

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#0f172a" rx="8"/>',
        f'<text x="24" y="34" fill="#f8fafc" font-family="system-ui, sans-serif" font-size="16" font-weight="600">{escape(title)}</text>',
    ]
    for idx, c in enumerate(concepts):
        y = top_pad + idx * row_h
        bar_w = max(8.0, (c.score / max_score) * 420.0)
        color = "#38bdf8" if c.polarity == "rheme" else ("#a78bfa" if c.polarity == "theme" else "#34d399")
        lines.append(
            f'<text x="24" y="{y + 16}" fill="#cbd5e1" font-family="monospace" font-size="12">{escape(c.term[:26])}</text>'
        )
        lines.append(f'<rect x="230" y="{y + 4}" width="{bar_w:.1f}" height="16" fill="{color}" rx="3"/>')
        lines.append(
            f'<text x="{238 + bar_w:.1f}" y="{y + 16}" fill="#94a3b8" font-family="monospace" font-size="11">{c.score:.2f} ({c.occurrences}x)</text>'
        )
    lines.append("</svg>")
    return "\n".join(lines)
