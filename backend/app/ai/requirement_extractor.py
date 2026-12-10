"""Requirement extraction from technical and presales sections (FR-1.10, D6)."""

from collections.abc import Sequence

from app.ai.entity_extractor import EntityExtractor
from app.ai.found_requirement import FoundRequirement
from app.ai.split_section import SplitSection
from app.domain.section_category import SectionCategory


class RequirementExtractor:
    """Turns every sentence with a configured modal phrase ("shall", "must", ...) into a proposed requirement.

    Only sections of the configured categories are read; sentences shorter than
    the minimum word count and repeated sentences are skipped. Implements FR-1.10 (D6).
    """

    def __init__(
        self,
        entity_extractor: EntityExtractor,
        modal_phrases: tuple[str, ...],
        categories: frozenset[SectionCategory],
        min_words: int,
    ) -> None:
        """Keep the spaCy wrapper and the extraction rules."""
        self._entity_extractor = entity_extractor
        self._modal_phrases = modal_phrases
        self._categories = categories
        self._min_words = min_words

    def extract(
        self, sections: Sequence[SplitSection], categories: Sequence[SectionCategory]
    ) -> list[FoundRequirement]:
        """Requirement sentences in document order; `categories` holds one category per section."""
        found: dict[str, FoundRequirement] = {}
        for section, category in zip(sections, categories, strict=True):
            if category not in self._categories:
                continue
            for text, modal in self._entity_extractor.sentences_with_modal(section.text, self._modal_phrases):
                if modal is not None and len(text.split()) >= self._min_words:
                    found.setdefault(text.lower(), FoundRequirement(section.position, text))
        return list(found.values())
