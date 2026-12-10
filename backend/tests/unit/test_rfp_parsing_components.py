"""Unit tests of the RFP parsing components (Module 1) with a blank spaCy pipeline and synthetic text."""

import dataclasses
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from app.ai.client_format import ClientFormat
from app.ai.client_format_detector import ClientFormatDetector
from app.ai.closing_date_extractor import ClosingDateExtractor
from app.ai.delivery_scope_detector import DeliveryScopeDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.entity_extractor import EntityExtractor
from app.ai.found_entity import FoundEntity
from app.ai.requirement_extractor import RequirementExtractor
from app.ai.section_classifier import SectionClassifier
from app.ai.section_splitter import SectionSplitter
from app.ai.split_section import SplitSection
from app.core.errors import ValidationFailedError
from app.core.settings import BACKEND_ROOT
from app.domain.entity_type import EntityType
from app.domain.section_category import SectionCategory
from app.infrastructure.rule_config import RuleConfig
from app.security.file_kind import FileKind
from tests.support.blank_spacy import blank_spacy_loader
from tests.support.rfp_files import RfpFiles

CONFIG_DIR: Path = BACKEND_ROOT / "config"
RULES = RuleConfig(CONFIG_DIR)


@pytest.fixture(scope="module")
def entity_extractor() -> EntityExtractor:
    """Entity extractor on a blank pipeline with the configured EntityRuler."""
    return EntityExtractor(blank_spacy_loader(CONFIG_DIR), RULES.unit_table())


def test_docx_text_is_extracted_with_heading_levels() -> None:
    """FR-1.2: python-docx text with Heading styles."""
    content = RfpFiles.docx([("1. Scope of Work", ["The bidder shall supply routers."])])
    document = DocumentTextExtractor().extract(content, FileKind.DOCX)
    assert document.blocks[0].heading_level == 1
    assert "supply routers" in document.full_text
    assert document.page_count == 1


def test_pdf_text_is_extracted_with_pymupdf() -> None:
    """FR-1.2: PyMuPDF text extraction."""
    content = RfpFiles.pdf(["1. Technical Requirements", "The router shall support BGP."])
    document = DocumentTextExtractor().extract(content, FileKind.PDF)
    assert "support BGP" in document.full_text
    assert document.page_count == 1


def test_file_without_text_is_refused() -> None:
    """FR-1.2: a PDF without a text layer cannot be parsed."""
    with pytest.raises(ValidationFailedError):
        DocumentTextExtractor().extract(RfpFiles.pdf([]), FileKind.PDF)


def test_unknown_client_format_falls_back_to_generic() -> None:
    """FR-1.6: no detection string matches, so generic rules apply (None)."""
    detector = ClientFormatDetector((ClientFormat("ClientA", ("Client A Tender Ref",), ()),))
    assert detector.detect("A tender of another operator") is None
    assert detector.detect("CLIENT A TENDER REF 12/2026").name == "ClientA"


def test_splitter_uses_numbered_headings_of_generic_rules() -> None:
    """FR-1.6 (generic rules): numbered headings start sections; text before the first is the preamble."""
    content = RfpFiles.pdf(
        ["Invitation to bid", "1. Technical Requirements", "The router shall support BGP.", "2. Legal Terms", "x."]
    )
    document = DocumentTextExtractor().extract(content, FileKind.PDF)
    rules = dataclasses.replace(RULES.heading_rules(), min_section_chars=0)
    sections = SectionSplitter(rules).split(document, None)
    assert [section.heading for section in sections] == ["Preamble", "1. Technical Requirements", "2. Legal Terms"]
    assert "support BGP" in sections[1].text


def test_entities_include_equipment_quantity_protocol_and_spec_value(entity_extractor: EntityExtractor) -> None:
    """FR-1.4: equipment with quantity, protocol and specification value."""
    found = entity_extractor.extract_entities("Supply 4 core router units supporting BGP with 100 Gbps uplinks.")
    assert FoundEntity(EntityType.EQUIPMENT, "core router", 4) in found
    assert FoundEntity(EntityType.PROTOCOL, "BGP") in found
    assert FoundEntity(EntityType.SPEC_VALUE, "100 Gbps") in found


def test_network_generation_names_are_not_specification_values(entity_extractor: EntityExtractor) -> None:
    """FR-1.4: '5G' is not read as 5 Gbps (decision I26)."""
    found = entity_extractor.extract_entities("The 5G core is out of scope.")
    assert all(entity.entity_type is not EntityType.SPEC_VALUE for entity in found)


def test_delivery_scope_by_keyword_phrases(entity_extractor: EntityExtractor) -> None:
    """FR-1.5: keyword phrases detect supply and migrate (no parser in the blank pipeline)."""
    detector = DeliveryScopeDetector(RULES.scope_cues(), entity_extractor)
    scope = detector.detect(["Supply of routers.", "Migration of existing services."])
    assert scope == ["supply", "migrate"]
    assert detector.detect([""]) == []


def test_requirements_come_from_modal_sentences_of_technical_and_presales_sections(
    entity_extractor: EntityExtractor,
) -> None:
    """FR-1.10 (D6): modal sentences, minimum length, no duplicates, other categories skipped."""
    extractor = RequirementExtractor(
        entity_extractor, RULES.requirement_modal_phrases(), RULES.requirement_categories(), 5
    )
    sections = [
        SplitSection(
            0, "Technical", "The router shall support 100 Gbps. It is blue. The router shall support 100 Gbps.", 1
        ),
        SplitSection(1, "Legal", "The bidder shall accept the contract terms.", 2),
        SplitSection(2, "Presales", "Bidders must submit three customer references.", 3),
    ]
    categories = [SectionCategory.TECHNICAL, SectionCategory.LEGAL, SectionCategory.PRESALES]
    found = extractor.extract(sections, categories)
    assert [(item.section_position, item.text) for item in found] == [
        (0, "The router shall support 100 Gbps."),
        (2, "Bidders must submit three customer references."),
    ]


class _CountingPipeline:
    """Wraps a spaCy pipeline and counts the texts it parses."""

    def __init__(self, nlp) -> None:
        self._nlp = nlp
        self.parsed: list[str] = []

    def __call__(self, text: str):
        self.parsed.append(text)
        return self._nlp(text)

    def has_pipe(self, name: str) -> bool:
        return self._nlp.has_pipe(name)


def test_extraction_branches_share_one_parse_per_section() -> None:
    """FR-1.7 (PER-1): inside shared_parses a section is parsed once for entities, requirements and scope."""
    counting = _CountingPipeline(blank_spacy_loader(CONFIG_DIR)())
    extractor = EntityExtractor(lambda: counting, RULES.unit_table())
    text = "The bidder shall supply 4 core routers."
    with extractor.shared_parses():
        extractor.extract_entities(text)
        extractor.sentences_with_modal(text, RULES.requirement_modal_phrases())
        extractor.governed_verb_lemmas(text)
    extractor.extract_entities(text)
    assert counting.parsed == [text, text]


def test_closing_date_and_time_are_read_day_first_in_local_time(entity_extractor: EntityExtractor) -> None:
    """FR-1.9 (D12): date after a closing-date phrase, with time, day first, Asia/Karachi."""
    extractor = ClosingDateExtractor(entity_extractor, RULES.closing_date_rules(), True, "Asia/Karachi")
    candidates = extractor.extract("Instructions. Bid closing date: 05/11/2026 at 14:30 hrs. Opening follows.")
    assert candidates[0].value == datetime(2026, 11, 5, 14, 30, tzinfo=ZoneInfo("Asia/Karachi"))
    assert candidates[0].source == "Instructions. Bid closing date: 05/11/2026 at 14:30 hrs. Opening follows."


def test_closing_date_with_month_name(entity_extractor: EntityExtractor) -> None:
    """FR-1.9: written month names are understood."""
    extractor = ClosingDateExtractor(entity_extractor, RULES.closing_date_rules(), True, "Asia/Karachi")
    candidates = extractor.extract("The submission deadline is 28 November 2026, 17:00.\n2. Scope of Work")
    assert candidates[0].value.date().isoformat() == "2026-11-28"
    assert (candidates[0].value.hour, candidates[0].value.minute) == (17, 0)
    assert candidates[0].source == "The submission deadline is 28 November 2026, 17:00."


def test_no_closing_date_means_manual_entry(entity_extractor: EntityExtractor) -> None:
    """FR-1.9: nothing found returns no candidates, so the engineer enters the date."""
    extractor = ClosingDateExtractor(entity_extractor, RULES.closing_date_rules(), True, "Asia/Karachi")
    assert extractor.extract("This document has no deadline information.") == []


def test_section_labels_cover_exactly_the_five_categories() -> None:
    """FR-1.3: the zero-shot labels are the five fixed categories."""
    assert set(RULES.section_labels().wording) == set(SectionCategory)


class _FakeTokenizer:
    def encode(self, text: str, add_special_tokens: bool) -> list[str]:
        assert add_special_tokens is False
        return text.split()

    def decode(self, tokens: list[str]) -> str:
        return " ".join(tokens)


class _FakeZeroShotPipeline:
    """Stands in for the transformers zero-shot pipeline; always prefers the legal label."""

    tokenizer = _FakeTokenizer()

    def __init__(self) -> None:
        self.inputs: list[str] = []

    def __call__(self, inputs: list[str], candidate_labels: list[str], hypothesis_template: str, batch_size: int):
        self.inputs = inputs
        legal = RULES.section_labels().wording[SectionCategory.LEGAL]
        others = [label for label in candidate_labels if label != legal]
        return [{"labels": [legal, *others], "scores": [0.8] + [0.05] * len(others)} for _ in inputs]


def test_classifier_maps_label_wording_to_category_and_truncates_input() -> None:
    """FR-1.3 (D3): heading + text cut to the token limit; the best label maps back to its category."""
    classifier = SectionClassifier("test-model", RULES.section_labels(), Path("/tmp"), 4, 3, 1200)
    fake = _FakeZeroShotPipeline()
    classifier._pipeline = fake  # the real model is not loaded in unit tests
    result = classifier.classify([SplitSection(0, "Liability", "The contractor shall be liable for damages.", 1)])
    assert result[0].category is SectionCategory.LEGAL
    assert result[0].confidence == pytest.approx(0.8)
    assert fake.inputs == ["Liability The contractor"]
    assert classifier.classify([]) == []
