"""Unit tests of checklist extraction (Module 2, D11) with a fake LLM and a blank spaCy pipeline."""

from pathlib import Path

import pytest

from app.ai.checklist_document import ChecklistDocument, ChecklistExtraction
from app.ai.checklist_extractor import ChecklistExtractor
from app.ai.checklist_section import ChecklistSection
from app.ai.entity_extractor import EntityExtractor
from app.core.settings import BACKEND_ROOT
from app.domain.section_category import SectionCategory
from app.domain.team import Team
from app.infrastructure.rule_config import RuleConfig
from tests.fakes.fake_llm_client import FakeLLMClient
from tests.support.blank_spacy import blank_spacy_loader

CONFIG_DIR: Path = BACKEND_ROOT / "config"
RULES = RuleConfig(CONFIG_DIR)
SECTIONS = [
    ChecklistSection(0, "Instructions to Bidders", "Bidders shall submit a bid security.", SectionCategory.PRESALES),
    ChecklistSection(1, "Financial Bid", "A bank statement may be attached.", SectionCategory.FINANCIAL),
]


def _document(name: str, sentence: str, section: int, mandatory: bool = True, team: Team = Team.SALES):
    return ChecklistDocument(
        document_name=name, mandatory=mandatory, responsible_team=team, source_sentence=sentence, section_number=section
    )


def _extractor(answer: ChecklistExtraction, chunk_chars: int = 12000) -> tuple[ChecklistExtractor, FakeLLMClient]:
    llm = FakeLLMClient(answer, tokens=250)
    entity_extractor = EntityExtractor(blank_spacy_loader(CONFIG_DIR), RULES.unit_table())
    return ChecklistExtractor(llm, entity_extractor, RULES.checklist_rules(), chunk_chars, 2), llm


def test_modal_verb_decides_mandatory_or_optional_fr_2_2() -> None:
    """FR-2.2: "shall" -> mandatory and "may" -> optional, whatever flag the LLM returned."""
    answer = ChecklistExtraction(
        documents=[
            _document("Bid security", "Bidders shall submit a bid security.", 0, mandatory=False),
            _document("Bank statement", "A bank statement may be attached.", 1, mandatory=True),
        ]
    )
    items, tokens = _extractor(answer)[0].extract(SECTIONS)
    assert [(item.document_name, item.is_mandatory) for item in items] == [
        ("Bid security", True),
        ("Bank statement", False),
    ]
    assert tokens == 250


@pytest.mark.parametrize("sentence", ["The bidder should attach CVs.", "The bidder must attach CVs."])
def test_should_and_must_are_mandatory_fr_2_2(sentence: str) -> None:
    """FR-2.2 business rule: "should" is mandatory by default, like "must"."""
    answer = ChecklistExtraction(documents=[_document("CVs", sentence, 0, mandatory=False)])
    assert _extractor(answer)[0].extract(SECTIONS)[0][0].is_mandatory is True


def test_llm_flag_is_used_without_a_modal_verb_fr_2_2() -> None:
    """D11: a sentence without a modal verb keeps the LLM's mandatory flag."""
    answer = ChecklistExtraction(documents=[_document("Annex A form", "Annex A: bid form.", 0, mandatory=False)])
    assert _extractor(answer)[0].extract(SECTIONS)[0][0].is_mandatory is False


def test_team_comes_from_the_section_category_fr_2_3() -> None:
    """FR-2.3: the team follows the Module 1 category of the source section; the LLM team is the fallback."""
    answer = ChecklistExtraction(
        documents=[
            _document("Bank statement", "A bank statement may be attached.", 1, team=Team.PRESALES),
            _document("Unknown section form", "Attach the form.", 99, team=Team.PRESALES),
        ]
    )
    items = _extractor(answer)[0].extract(SECTIONS)[0]
    assert [item.team for item in items] == [Team.FINANCE, Team.PRESALES]


def test_duplicates_are_merged_by_normalised_name_fr_2_1() -> None:
    """D11: the same document from two chunks is one item, mandatory if any request is mandatory."""
    answer = ChecklistExtraction(
        documents=[
            _document("Bank Statement", "A bank statement may be attached.", 1),
            _document("bank statement.", "Bidders shall submit a bank statement.", 0),
        ]
    )
    items = _extractor(answer)[0].extract(SECTIONS)[0]
    assert [(item.document_name, item.is_mandatory) for item in items] == [("Bank Statement", True)]


def test_text_is_sent_in_marked_chunks_fr_2_1() -> None:
    """FR-2.1: every section is sent with its [§n] marker, in chunks no longer than the limit."""
    extractor, llm = _extractor(ChecklistExtraction(documents=[]), chunk_chars=70)
    extractor.extract(SECTIONS)
    prompts = sorted(llm.prompts)
    assert [prompt.split("\n")[0] for prompt in prompts] == ["[§0] Instructions to Bidders", "[§1] Financial Bid"]
    assert all(len(prompt) <= 70 for prompt in prompts)
    assert len(extractor.chunks(SECTIONS[:1] * 3)) == 3
