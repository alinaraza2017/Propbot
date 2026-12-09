"""Splits extracted RFP text into sections at headings (D1, FR-1.3)."""

import re
import statistics
from typing import Final

from app.ai.client_format import ClientFormat
from app.ai.extracted_document import ExtractedDocument
from app.ai.heading_rules import HeadingRules
from app.ai.split_section import SplitSection
from app.ai.text_block import TextBlock

_PREAMBLE_HEADING: Final = "Preamble"
_SENTENCE_END: Final = (".", ";", ",", ":")


class SectionSplitter:
    """Detects headings from Word heading styles, numbering patterns (1., 1.1, A., Section 2) and, in
    PDFs, lines set larger than the body text or fully in bold. Client heading patterns are tried before
    the generic ones (FR-1.6). Text before the first heading becomes a "Preamble" section.
    Implements FR-1.3, FR-1.6 (D1).
    """

    def __init__(self, rules: HeadingRules) -> None:
        """Keep the generic heading rules."""
        self._rules = rules

    def split(self, document: ExtractedDocument, client_format: ClientFormat | None) -> list[SplitSection]:
        """Return the sections of `document` in reading order; headings without body text are kept as context."""
        patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in (*(client_format.heading_patterns if client_format else ()), *self._rules.patterns)
        ]
        body_size = self._body_font_size(document.blocks)
        sections: list[SplitSection] = []
        heading, page, lines = _PREAMBLE_HEADING, 1, []
        for block in document.blocks:
            if self._is_heading(block, patterns, body_size):
                if lines:
                    sections.append(SplitSection(len(sections) + 1, heading, "\n".join(lines), page))
                    heading, lines = block.text, []
                else:
                    # Consecutive headings (e.g. "3 Technical" then "3.1 Switching") are kept together.
                    heading = block.text if heading == _PREAMBLE_HEADING else f"{heading} – {block.text}"
                page = block.page
            else:
                lines.append(block.text)
        if lines:
            sections.append(SplitSection(len(sections) + 1, heading, "\n".join(lines), page))
        return sections

    def _is_heading(self, block: TextBlock, patterns: list[re.Pattern[str]], body_size: float) -> bool:
        if block.heading_level is not None:
            return True
        text = block.text.strip()
        if len(text.split()) > self._rules.max_heading_words or text.endswith(_SENTENCE_END):
            return False
        if any(pattern.match(text) for pattern in patterns):
            return True
        is_larger = body_size > 0 and block.font_size >= body_size * self._rules.heading_font_ratio
        return is_larger or (block.is_bold and text[:1].isupper())

    @staticmethod
    def _body_font_size(blocks: tuple[TextBlock, ...]) -> float:
        sizes = [block.font_size for block in blocks if block.font_size > 0]
        return statistics.median(sizes) if sizes else 0.0
