"""Generic heading rules of the section splitter (D1)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeadingRules:
    """Generic numbering patterns, the longest heading and the font-size ratio over body text. Implements FR-1.6."""

    patterns: tuple[str, ...]
    max_heading_words: int
    heading_font_ratio: float
