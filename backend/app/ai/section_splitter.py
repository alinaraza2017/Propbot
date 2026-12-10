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
_NUMBERED_HEADING: Final = re.compile(r"^(\d+(?:\.\d+)*)(?:(\.)\s*|\s+)(?=[A-Z])(.*)$")


class SectionSplitter:
    """A section starts only at a real heading: a Word heading style, a numbered clause (up to the configured
    depth), an annexure/schedule/part title, a client heading pattern (FR-1.6), or, when switched on, a line set
    in a larger or bold font. Table rows, table-of-contents entries and clause text stay inside the section that
    contains them. A section whose body is shorter than the configured minimum is merged into the previous
    section, so that fragments do not become sections. Text before the first heading is the "Preamble".
    Implements FR-1.3, FR-1.6 (D1).
    """

    def __init__(self, rules: HeadingRules) -> None:
        """Keep the heading rules."""
        self._rules = rules

    def split(self, document: ExtractedDocument, client_format: ClientFormat | None) -> list[SplitSection]:
        """Return the sections of `document` in reading order; headings without body text are kept as context."""
        patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in (*(client_format.heading_patterns if client_format else ()), *self._rules.patterns)
        ]
        body_size = self._body_font_size(document.blocks)
        raw: list[tuple[str, str, int]] = []
        heading, page, lines = _PREAMBLE_HEADING, 1, []
        for block in document.blocks:
            if self._is_heading(block, patterns, body_size):
                if lines:
                    raw.append((heading, "\n".join(lines), page))
                    heading, lines = block.text, []
                else:
                    # Consecutive headings (e.g. "3 Technical" then "3.1 Switching") are kept together.
                    heading = block.text if heading == _PREAMBLE_HEADING else f"{heading} – {block.text}"
                page = block.page
            else:
                lines.append(block.text)
        if lines:
            raw.append((heading, "\n".join(lines), page))
        return [SplitSection(position, *section) for position, section in enumerate(self._merged(raw), start=1)]

    def _merged(self, sections: list[tuple[str, str, int]]) -> list[tuple[str, str, int]]:
        """Append every fragment shorter than the minimum, with its heading, to the previous section."""
        merged: list[tuple[str, str, int]] = []
        for heading, text, page in sections:
            if merged and len(text) < self._rules.min_section_chars:
                previous_heading, previous_text, previous_page = merged[-1]
                merged[-1] = (previous_heading, f"{previous_text}\n{heading}\n{text}", previous_page)
            else:
                merged.append((heading, text, page))
        return merged

    def _is_heading(self, block: TextBlock, patterns: list[re.Pattern[str]], body_size: float) -> bool:
        if block.heading_level is not None:
            return True
        text = block.text.strip()
        if len(text.split()) > self._rules.max_heading_words or text.endswith(_SENTENCE_END):
            return False
        if "." * self._rules.toc_leader_dots in text:
            return False
        if self._is_numbered_heading(text) or any(pattern.match(text) for pattern in patterns):
            return True
        return self._rules.use_layout_headings and self._is_layout_heading(block, text, body_size)

    def _is_numbered_heading(self, text: str) -> bool:
        match = _NUMBERED_HEADING.match(text)
        if not match:
            return False
        number, dot, title = match.groups()
        # "5 QUALIFICATION CONDITIONS" is a heading; "900 GB", "4 TB memory" or "2 HBA cards" are table rows.
        is_title = bool(dot) or (title.isupper() and self._is_word_title(title))
        return is_title and number.count(".") + 1 <= self._rules.max_numbered_depth and self._is_title_case(title)

    @staticmethod
    def _is_word_title(title: str) -> bool:
        return not any(character.isdigit() for character in title) and any(len(word) >= 4 for word in title.split())

    def _is_title_case(self, title: str) -> bool:
        words = [word for word in title.split() if word[:1].isalpha()]
        capitalised = sum(word[0].isupper() for word in words)
        return bool(words) and capitalised / len(words) >= self._rules.min_title_word_ratio

    def _is_layout_heading(self, block: TextBlock, text: str, body_size: float) -> bool:
        is_larger = body_size > 0 and block.font_size >= body_size * self._rules.heading_font_ratio
        return is_larger or (block.is_bold and text[:1].isupper())

    @staticmethod
    def _body_font_size(blocks: tuple[TextBlock, ...]) -> float:
        sizes = [block.font_size for block in blocks if block.font_size > 0]
        return statistics.median(sizes) if sizes else 0.0
