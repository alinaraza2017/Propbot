"""Thresholds of descriptive matching (D9, FR-3.10)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceThresholds:
    """Score limits for FC and PC, and the low-confidence limit. Implements FR-3.9, FR-3.10."""

    fully_compliant: float
    partially_compliant: float
    needs_review: float
