"""Top-ranked evidence passage of one requirement and model (D9)."""

from dataclasses import dataclass

from app.ai.evidence_passage import EvidencePassage


@dataclass(frozen=True)
class RankedPassage:
    """The best passage and its 0-1 reranker score. Implements FR-3.9, FR-3.10."""

    passage: EvidencePassage
    score: float
