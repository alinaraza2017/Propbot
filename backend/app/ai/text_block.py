"""One line or paragraph of extracted RFP text with its layout hints (D1)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextBlock:
    """Text with page number, font size, bold flag and Word heading level (None when not a styled heading).

    Implements FR-1.2.
    """

    text: str
    page: int
    font_size: float = 0.0
    is_bold: bool = False
    heading_level: int | None = None
