"""LangGraph orchestration of RFP parsing (Figure 3.27, FR-1.2-FR-1.10)."""

import threading
from collections.abc import Sequence
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.ai.classification import Classification
from app.ai.client_format import ClientFormat
from app.ai.client_format_detector import ClientFormatDetector
from app.ai.closing_date_candidate import ClosingDateCandidate
from app.ai.closing_date_extractor import ClosingDateExtractor
from app.ai.delivery_scope_detector import DeliveryScopeDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.entity_extractor import EntityExtractor
from app.ai.extracted_document import ExtractedDocument
from app.ai.found_entity import FoundEntity
from app.ai.found_requirement import FoundRequirement
from app.ai.requirement_extractor import RequirementExtractor
from app.ai.section_classifier import SectionClassifier
from app.ai.section_splitter import SectionSplitter
from app.ai.split_section import SplitSection
from app.ai.stage_one_result import StageOneResult
from app.ai.stage_two_result import StageTwoResult
from app.domain.section_category import SectionCategory
from app.security.file_kind import FileKind


class _StageOneState(TypedDict, total=False):
    content: bytes
    kind: FileKind
    document: ExtractedDocument
    client_format: ClientFormat | None
    sections: list[SplitSection]
    classifications: list[Classification]


class _StageTwoState(TypedDict, total=False):
    sections: list[SplitSection]
    categories: list[SectionCategory]
    full_text: str
    entities: dict[int, list[FoundEntity]]
    delivery_scope: list[str]
    requirements: list[FoundRequirement]
    closing_dates: list[ClosingDateCandidate]


class RfpAnalysisPipeline:
    """Runs the parsing steps as two LangGraph graphs.

    Stage 1 (extract text -> detect client format -> split -> classify) produces
    the sections shown to the engineer within the FR-1.7 limit. Stage 2 runs the
    four extraction branches in parallel on the classified sections: entities of
    technical sections, delivery scope, requirements and the closing date.
    Implements FR-1.2-FR-1.7, FR-1.9, FR-1.10.
    """

    def __init__(
        self,
        text_extractor: DocumentTextExtractor,
        format_detector: ClientFormatDetector,
        splitter: SectionSplitter,
        classifier: SectionClassifier,
        entity_extractor: EntityExtractor,
        scope_detector: DeliveryScopeDetector,
        requirement_extractor: RequirementExtractor,
        closing_date_extractor: ClosingDateExtractor,
    ) -> None:
        """Keep the collaborators and compile both graphs."""
        self._text_extractor = text_extractor
        self._format_detector = format_detector
        self._splitter = splitter
        self._classifier = classifier
        self._entity_extractor = entity_extractor
        self._scope_detector = scope_detector
        self._requirement_extractor = requirement_extractor
        self._closing_date_extractor = closing_date_extractor
        # The local models are CPU-bound and not thread-safe, so one RFP is processed at a time.
        self._lock = threading.Lock()
        self._stage_one = self._build_stage_one()
        self._stage_two = self._build_stage_two()

    def warm_up(self) -> None:
        """Load both local models so the first upload does not wait for them. Implements FR-1.7, PER-1."""
        with self._lock:
            self._classifier.load()
            self._entity_extractor.load()

    def classify_document(self, content: bytes, kind: FileKind) -> StageOneResult:
        """Stage 1: text, client format and classified sections. Implements FR-1.2, FR-1.3, FR-1.6."""
        with self._lock:
            state = self._stage_one.invoke({"content": content, "kind": kind})
        return StageOneResult(state["document"], state["client_format"], state["sections"], state["classifications"])

    def extract_details(
        self, sections: Sequence[SplitSection], categories: Sequence[SectionCategory], full_text: str
    ) -> StageTwoResult:
        """Stage 2: entities, scope, requirements and closing date. Implements FR-1.4, FR-1.5, FR-1.9, FR-1.10."""
        with self._lock, self._entity_extractor.shared_parses():
            state = self._stage_two.invoke(
                {"sections": list(sections), "categories": list(categories), "full_text": full_text}
            )
        return StageTwoResult(state["entities"], state["delivery_scope"], state["requirements"], state["closing_dates"])

    def _build_stage_one(self) -> Any:
        graph = StateGraph(_StageOneState)
        steps = [
            ("extract_text", self._extract_text),
            ("detect_format", self._detect_format),
            ("split_sections", self._split_sections),
            ("classify_sections", self._classify_sections),
        ]
        previous = START
        for name, step in steps:
            graph.add_node(name, step)
            graph.add_edge(previous, name)
            previous = name
        graph.add_edge(previous, END)
        return graph.compile()

    def _build_stage_two(self) -> Any:
        graph = StateGraph(_StageTwoState)
        branches = {
            "extract_entities": self._extract_entities,
            "detect_delivery_scope": self._detect_delivery_scope,
            "extract_requirements": self._extract_requirements,
            "extract_closing_date": self._extract_closing_date,
        }
        for name, branch in branches.items():
            graph.add_node(name, branch)
            graph.add_edge(START, name)
            graph.add_edge(name, END)
        return graph.compile()

    def _extract_text(self, state: _StageOneState) -> _StageOneState:
        return {"document": self._text_extractor.extract(state["content"], state["kind"])}

    def _detect_format(self, state: _StageOneState) -> _StageOneState:
        return {"client_format": self._format_detector.detect(state["document"].full_text)}

    def _split_sections(self, state: _StageOneState) -> _StageOneState:
        return {"sections": self._splitter.split(state["document"], state["client_format"])}

    def _classify_sections(self, state: _StageOneState) -> _StageOneState:
        return {"classifications": self._classifier.classify(state["sections"])}

    def _extract_entities(self, state: _StageTwoState) -> _StageTwoState:
        return {
            "entities": {
                section.position: self._entity_extractor.extract_entities(section.text)
                for section in self._technical(state)
            }
        }

    def _detect_delivery_scope(self, state: _StageTwoState) -> _StageTwoState:
        return {"delivery_scope": self._scope_detector.detect([section.text for section in self._technical(state)])}

    def _extract_requirements(self, state: _StageTwoState) -> _StageTwoState:
        return {"requirements": self._requirement_extractor.extract(state["sections"], state["categories"])}

    def _extract_closing_date(self, state: _StageTwoState) -> _StageTwoState:
        return {"closing_dates": self._closing_date_extractor.extract(state["full_text"])}

    @staticmethod
    def _technical(state: _StageTwoState) -> list[SplitSection]:
        return [
            section
            for section, category in zip(state["sections"], state["categories"], strict=True)
            if category is SectionCategory.TECHNICAL
        ]
