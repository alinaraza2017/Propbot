"""Rules for finding the bid closing date (FR-1.9, D12)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ClosingDateRules:
    """Phrases that introduce the closing date and how far after them to look. Implements FR-1.9."""

    keywords: tuple[str, ...]
    window_chars: int
