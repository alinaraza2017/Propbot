"""Generic heading rules of the section splitter (D1)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HeadingRules:
    """Settings of the section splitter. Implements FR-1.6, OPS-5.

    patterns: generic heading patterns (annexure/schedule titles, lettered parts, "Section 2").
    max_heading_words: the longest line that can be a heading.
    max_numbered_depth: deepest numbered clause that is a heading (1 = "14." and "14 Title"; "14.2 ..." is clause text).
    toc_leader_dots: a line with this many dots in a row is a table-of-contents entry, never a heading.
    min_title_word_ratio: a numbered clause is a heading only when at least this share of its words start with a
    capital letter ("4. Eligible Bidders" is, "2. The goods shall be insured" is not).
    min_section_chars: a section with a shorter body is merged into the previous one.
    use_layout_headings: also treat lines set larger (heading_font_ratio) or in bold as headings.
    """

    patterns: tuple[str, ...]
    max_heading_words: int
    heading_font_ratio: float
    max_numbered_depth: int
    toc_leader_dots: int
    min_title_word_ratio: float
    min_section_chars: int
    use_layout_headings: bool
