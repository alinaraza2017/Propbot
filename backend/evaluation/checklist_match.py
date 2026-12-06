"""Comparison of one RFP's extracted checklist with its answer key (QUA-2)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChecklistMatch:
    """Matched (answer-key name, extracted name) pairs, missed answer-key names and extra extracted names."""

    matched: list[tuple[str, str]]
    missed: list[str]
    extra: list[str]

    @property
    def recall(self) -> float:
        """Share of answer-key documents that were found (QUA-2 target ≥ 0.90)."""
        expected = len(self.matched) + len(self.missed)
        return len(self.matched) / expected if expected else 0.0

    @property
    def precision(self) -> float:
        """Share of extracted items that are answer-key documents (QUA-2 target ≥ 0.80)."""
        extracted = len(self.matched) + len(self.extra)
        return len(self.matched) / extracted if extracted else 0.0
