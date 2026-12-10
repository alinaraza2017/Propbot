"""Section splitter rules (FR-1.6, FR-1.3, OPS-5).

The lines are heading and table-row examples taken from the six development RFPs (headings and one-line
table cells only, no body text); the body sentences are synthetic.
"""

import dataclasses
from pathlib import Path

from app.ai.client_format import ClientFormat
from app.ai.extracted_document import ExtractedDocument
from app.ai.section_splitter import SectionSplitter
from app.ai.text_block import TextBlock
from app.infrastructure.rule_config import RuleConfig

RULES = RuleConfig(Path(__file__).resolve().parents[2] / "config").heading_rules()
BODY = "The bidder shall supply the goods as described in this document and its annexures. " * 5


def _split(lines: list[str], rules=None, client_format: ClientFormat | None = None):
    blocks = tuple(TextBlock(line, 1) for line in lines)
    return (SectionSplitter(rules or RULES)).split(ExtractedDocument(blocks, 1), client_format)


def _headings(sections) -> list[str]:
    return [section.heading for section in sections]


def test_numbered_clause_headings_start_sections_but_sub_clauses_do_not_fr_1_6():
    """FR-1.6: '14. Bid prices and Discounts' is a heading; '14.2 All lots (contracts) …' stays in its section."""
    sections = _split(
        ["14. Bid prices and Discounts", BODY, "14.2 All lots (contracts) and items must be listed and", BODY]
    )
    assert _headings(sections) == ["14. Bid prices and Discounts"]
    assert "14.2 All lots" in sections[0].text


def test_table_rows_stay_inside_their_section_fr_1_6():
    """FR-1.6: table cells such as 'S. No', '4 TB memory DDR5 per server or higher.' and '900 GB' are not headings."""
    sections = _split(
        [
            "3. Technical Specifications",
            BODY,
            "S. No",
            "4 TB memory DDR5 per server or higher",
            "900 GB",
            "50 HZ; 220 VAC",
            BODY,
        ]
    )
    assert _headings(sections) == ["3. Technical Specifications"]


def test_uppercase_clause_without_a_dot_is_a_heading_fr_1_6():
    """FR-1.6: '5 QUALIFICATION CONDITIONS OF BIDDERS' (NTC style) starts a section."""
    assert _headings(_split(["5 QUALIFICATION CONDITIONS OF BIDDERS", BODY])) == [
        "5 QUALIFICATION CONDITIONS OF BIDDERS"
    ]


def test_table_of_contents_entries_and_lowercase_schedule_text_are_not_headings_fr_1_6():
    """FR-1.6: dot-leader lines and sentences that begin with 'schedule' stay in the section text."""
    sections = _split(
        [
            "A. General",
            "Section I - Instructions to Bidders ........................ 5",
            "schedule prescribed by the Procuring Agency in the Schedule of Requirements",
            "d. Pursuant to the Bank's Anti-Corruption Guidelines, and in accordance with the",
            BODY,
        ]
    )
    assert _headings(sections) == ["A. General"]


def test_annexure_titles_and_client_patterns_are_headings_fr_1_6():
    """FR-1.6: 'Annexure B' (generic) and 'ANNEX-A: BILL OF QUANTITY' (NTC client pattern) start sections."""
    ntc = ClientFormat("NTC", ("National Telecommunication Corporation",), ("^annex-[A-Z]\\d*:",))
    sections = _split(["Annexure B", BODY, "ANNEX-A: BILL OF QUANTITY", BODY], client_format=ntc)
    assert _headings(sections) == ["Annexure B", "ANNEX-A: BILL OF QUANTITY"]
    assert _headings(_split(["ANNEX-A: BILL OF QUANTITY", BODY])) == ["Preamble"]


def test_fragments_shorter_than_the_minimum_merge_into_the_previous_section_fr_1_6():
    """FR-1.6, OPS-5: a section with a body below min_section_chars is merged into the previous one."""
    lines = ["1. Scope of Bid", BODY, "2. Source of Funds", "Short.", "3. Fraud and Corruption", BODY]
    merged = _split(lines)
    assert _headings(merged) == ["1. Scope of Bid", "3. Fraud and Corruption"]
    assert "2. Source of Funds" in merged[0].text
    kept = _split(lines, dataclasses.replace(RULES, min_section_chars=0))
    assert len(kept) == 3


def test_layout_headings_are_used_only_when_switched_on_fr_1_6():
    """FR-1.6, OPS-5: a bold line is a heading only with use_layout_headings."""
    blocks = (TextBlock("Hard Drives", 1, 10.0, True), TextBlock(BODY, 1, 10.0, False))
    document = ExtractedDocument(blocks, 1)
    assert _headings(SectionSplitter(RULES).split(document, None)) == ["Preamble"]
    layout = dataclasses.replace(RULES, use_layout_headings=True, min_section_chars=0)
    assert _headings(SectionSplitter(layout).split(document, None)) == ["Hard Drives"]


def test_word_heading_styles_are_always_headings_fr_1_6():
    """FR-1.6: a Word heading style starts a section whatever its text."""
    blocks = (TextBlock("Scope", 1, heading_level=1), TextBlock(BODY, 1))
    assert _headings(SectionSplitter(RULES).split(ExtractedDocument(blocks, 1), None)) == ["Scope"]
