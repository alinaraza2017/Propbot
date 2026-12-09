"""Configured tuning values of compliance rating (OPS-5)."""

from dataclasses import dataclass

from app.domain.evidence_thresholds import EvidenceThresholds


@dataclass(frozen=True)
class RatingPolicy:
    """PC tolerance of rule-based rating and the thresholds of descriptive matching.

    Implements FR-3.3, FR-3.9, FR-3.10, OPS-5.
    """

    tolerance: float
    thresholds: EvidenceThresholds
