"""A candidate evidence passage of a model (D9)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidencePassage:
    """Passage text and where it comes from, e.g. "Datasheet p.4" or "Specification". Implements FR-3.9."""

    text: str
    reference: str

    def as_evidence(self) -> str:
        """The evidence reference stored on a compliance row (FR-3.10)."""
        return f'{self.reference} · "{self.text}"'
