"""Data models for pause-effect v2.0.0."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any


class PauseKind(str, Enum):
    """6-tier prosodic & orthographic pause boundary taxonomy."""

    HEADING = "HEADING"
    DEFINITIONAL = "DEFINITIONAL"
    TERMINAL = "TERMINAL"
    SEMICOLON_DASH = "SEMICOLON_DASH"
    CLAUSE_COMMA = "CLAUSE_COMMA"
    PARENTHETICAL_QUOTE = "PARENTHETICAL_QUOTE"


PAUSE_WEIGHTS: dict[PauseKind, float] = {
    PauseKind.HEADING: 3.0,
    PauseKind.DEFINITIONAL: 2.4,
    PauseKind.TERMINAL: 2.0,
    PauseKind.SEMICOLON_DASH: 1.6,
    PauseKind.CLAUSE_COMMA: 1.2,
    PauseKind.PARENTHETICAL_QUOTE: 1.1,
}

PAUSE_POLARITY: dict[PauseKind, str] = {
    PauseKind.HEADING: "theme",
    PauseKind.DEFINITIONAL: "theme",
    PauseKind.TERMINAL: "rheme",
    PauseKind.SEMICOLON_DASH: "rheme",
    PauseKind.CLAUSE_COMMA: "rheme",
    PauseKind.PARENTHETICAL_QUOTE: "modifier",
}


@dataclass(frozen=True, slots=True)
class PauseAnchor:
    """Single word/phrase anchored at a verified prosodic pause boundary."""

    token: str
    phrase: str
    kind: PauseKind
    weight: float
    polarity: str
    position_ratio: float
    char_offset: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["kind"] = str(self.kind)
        return data


@dataclass(frozen=True, slots=True)
class ConceptScore:
    """Ranked topical concept aggregated from one or more pause anchors."""

    term: str
    score: float
    occurrences: int
    dominant_kind: PauseKind
    polarity: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "term": self.term,
            "score": round(self.score, 4),
            "occurrences": self.occurrences,
            "dominant_kind": str(self.dominant_kind),
            "polarity": self.polarity,
        }


@dataclass(frozen=True, slots=True)
class PauseExtractionResult:
    """Complete sparse pause-boundary extraction output."""

    language: str
    backend: str
    total_tokens: int
    anchors_count: int
    sampling_ratio: float
    concepts: list[ConceptScore]
    themes: list[str]
    rhemes: list[str]
    anchors: list[PauseAnchor]
    fingerprint_fnv1a64: int
    fingerprint_sha256: str

    def to_dict(self, *, include_anchors: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "language": self.language,
            "backend": self.backend,
            "total_tokens": self.total_tokens,
            "anchors_count": self.anchors_count,
            "sampling_ratio": round(self.sampling_ratio, 6),
            "concepts": [c.to_dict() for c in self.concepts],
            "themes": self.themes,
            "rhemes": self.rhemes,
            "fingerprint_fnv1a64": f"0x{self.fingerprint_fnv1a64:016x}",
            "fingerprint_sha256": self.fingerprint_sha256,
        }
        if include_anchors:
            payload["anchors"] = [a.to_dict() for a in self.anchors]
        return payload


@dataclass(frozen=True, slots=True)
class CompressedSkeleton:
    """Zero-GPU prosodic context compression result."""

    original_chars: int
    compressed_chars: int
    compression_ratio: float
    kept_segments: int
    total_segments: int
    compressed_text: str
    preserved_themes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_chars": self.original_chars,
            "compressed_chars": self.compressed_chars,
            "compression_ratio": round(self.compression_ratio, 6),
            "kept_segments": self.kept_segments,
            "total_segments": self.total_segments,
            "compressed_text": self.compressed_text,
            "preserved_themes": self.preserved_themes,
        }


@dataclass(frozen=True, slots=True)
class CadenceProfile:
    """Prosodic cadence, clause burstiness, and pause-tier entropy profile."""

    language: str
    total_tokens: int
    pause_count: int
    pause_density: float
    clause_len_mean: float
    clause_len_stddev: float
    burstiness: float
    tier_entropy_bits: float
    tier_distribution: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "language": self.language,
            "total_tokens": self.total_tokens,
            "pause_count": self.pause_count,
            "pause_density": round(self.pause_density, 6),
            "clause_len_mean": round(self.clause_len_mean, 4),
            "clause_len_stddev": round(self.clause_len_stddev, 4),
            "burstiness": round(self.burstiness, 4),
            "tier_entropy_bits": round(self.tier_entropy_bits, 4),
            "tier_distribution": self.tier_distribution,
        }


@dataclass(frozen=True, slots=True)
class SimilarityResult:
    """Sub-millisecond topical similarity over pause-anchor vectors."""

    cosine_similarity: float
    jaccard_similarity: float
    shared_terms: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "cosine_similarity": round(self.cosine_similarity, 6),
            "jaccard_similarity": round(self.jaccard_similarity, 6),
            "shared_terms": self.shared_terms,
        }
