"""Submission checklist extraction with GPT-4o-mini and spaCy (Figure 3.28, D11)."""

import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Final

from app.ai.checklist_document import ChecklistDocument, ChecklistExtraction
from app.ai.checklist_rules import ChecklistRules
from app.ai.checklist_section import ChecklistSection
from app.ai.entity_extractor import EntityExtractor
from app.ai.found_checklist_item import FoundChecklistItem
from app.ai.llm_client import LLMClient
from app.ai.llm_result import LLMResult
from app.domain.section_category import SectionCategory

_NAME_NOISE: Final = re.compile(r"[^a-z0-9]+")
_INSTRUCTIONS: Final = (
    "You read part of a telecom tender (RFP). List every document the bidder must or may submit with the bid "
    "(certificates, forms, securities, letters, proposals, CVs, references, catalogues). Use only documents the "
    "text asks for; never add documents that are not requested. Each section starts with a marker [§n]; give n "
    "of the section that contains the request and copy the requesting sentence exactly. Return an empty list "
    "when the text asks for no documents."
)


class ChecklistExtractor:
    """Builds the submission checklist from the classified RFP sections.

    The text is sent to GPT-4o-mini in chunks with a structured JSON schema
    (document_name, mandatory, responsible_team, source sentence, section). The
    mandatory flag then comes from the modal verb of the source sentence found by
    spaCy ("shall", "must", "should" mandatory; "may" optional), and the LLM's
    flag is used only when the sentence has no modal verb. The team comes from
    the category of the source section (Module 1 classifier output), else from
    the LLM. Items of all chunks are merged by normalised document name.
    Implements FR-2.1, FR-2.2, FR-2.3 (D11).
    """

    def __init__(
        self,
        llm_client: LLMClient,
        entity_extractor: EntityExtractor,
        rules: ChecklistRules,
        chunk_chars: int,
        parallel_calls: int,
    ) -> None:
        """Keep the AI collaborators and the chunking settings."""
        self._llm_client = llm_client
        self._entity_extractor = entity_extractor
        self._rules = rules
        self._chunk_chars = chunk_chars
        self._parallel_calls = parallel_calls

    @property
    def model(self) -> str:
        """Name of the LLM used (recorded with the token usage, OPS-3)."""
        return self._llm_client.model

    def extract(self, sections: Sequence[ChecklistSection]) -> tuple[list[FoundChecklistItem], int]:
        """Checklist items in document order and the tokens used. Implements FR-2.1-FR-2.3."""
        chunks = self.chunks(sections)
        with ThreadPoolExecutor(max_workers=self._parallel_calls) as pool:
            results = list(pool.map(self._ask, chunks))
        category_of = {section.position: section.category for section in sections}
        merged: dict[str, FoundChecklistItem] = {}
        for result in results:
            for document in result.value.documents:
                self._merge(merged, self._complete(document, category_of))
        return list(merged.values()), sum(result.tokens for result in results)

    def chunks(self, sections: Sequence[ChecklistSection]) -> list[str]:
        """Section texts with [§n] markers, packed into chunks of at most `chunk_chars` characters."""
        chunks: list[str] = []
        current = ""
        for section in sections:
            marked = f"[§{section.position}] {section.heading}\n{section.text}\n\n"
            for piece in self._pieces(marked):
                if current and len(current) + len(piece) > self._chunk_chars:
                    chunks.append(current)
                    current = ""
                current += piece
        return [*chunks, current] if current.strip() else chunks

    def _pieces(self, text: str) -> list[str]:
        return [text[start : start + self._chunk_chars] for start in range(0, len(text), self._chunk_chars)]

    def _ask(self, chunk: str) -> LLMResult[ChecklistExtraction]:
        return self._llm_client.extract_json(chunk, ChecklistExtraction, _INSTRUCTIONS)

    def _complete(self, document: ChecklistDocument, category_of: dict[int, SectionCategory]) -> FoundChecklistItem:
        modal = self._entity_extractor.modal_verb_of(
            document.source_sentence, self._rules.mandatory_modals + self._rules.optional_modals
        )
        is_mandatory = document.mandatory if modal is None else modal in self._rules.mandatory_modals
        category = category_of.get(document.section_number)
        team = self._rules.team_by_category.get(category, document.responsible_team)
        return FoundChecklistItem(document.document_name.strip(), is_mandatory, team, document.source_sentence)

    @staticmethod
    def _merge(merged: dict[str, FoundChecklistItem], item: FoundChecklistItem) -> None:
        key = _NAME_NOISE.sub(" ", item.document_name.lower()).strip()
        if not key:
            return
        known = merged.get(key)
        # The same document asked for twice stays one item; it is mandatory if any request is mandatory.
        if known is None or (item.is_mandatory and not known.is_mandatory):
            merged[key] = (
                item
                if known is None
                else FoundChecklistItem(known.document_name, True, known.team, known.source_sentence)
            )
