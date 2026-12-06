"""Entities, sentences, modal verbs, dates and governed verbs with spaCy (FR-1.4, FR-1.5, FR-2.2)."""

import re
from collections.abc import Callable
from typing import Any, Final

from app.ai.found_entity import FoundEntity
from app.domain.entity_type import EntityType
from app.domain.unit_table import UnitTable

_NUMBER_LABELS: Final = frozenset({"CARDINAL", "QUANTITY"})
_DATE_LABELS: Final = frozenset({"DATE", "TIME"})
_RULER_LABELS: Final = frozenset({EntityType.EQUIPMENT.value, EntityType.PROTOCOL.value})
_OBJECT_DEPENDENCIES: Final = frozenset({"dobj", "obj", "pobj", "nsubjpass", "attr"})


class EntityExtractor:
    """Wraps the spaCy pipeline (en_core_web_trf + EntityRuler) used on technical text.

    Equipment and protocol names come from the ruler, quantities from spaCy's
    CARDINAL/QUANTITY entities and specification values from "number + unit"
    patterns of the unit table. The pipeline is created on first use.
    Implements FR-1.4, FR-1.5, FR-2.2 (D5).
    """

    def __init__(self, nlp_loader: Callable[[], Any], unit_table: UnitTable) -> None:
        """Keep the pipeline loader and compile the specification-value pattern."""
        self._nlp_loader = nlp_loader
        self._nlp: Any = None
        self._spec_value = re.compile(rf"\b\d+(?:[.,]\d+)?\s*(?:{unit_table.alias_pattern})(?![A-Za-z])", re.IGNORECASE)

    def extract_entities(self, text: str) -> list[FoundEntity]:
        """Equipment, protocols, quantities and specification values in `text`, without duplicates."""
        doc = self._pipeline()(text)
        found: list[FoundEntity] = []
        for entity in doc.ents:
            if entity.label_ in _RULER_LABELS:
                found.append(FoundEntity(EntityType(entity.label_), entity.text, self._quantity_before(doc, entity)))
            elif entity.label_ in _NUMBER_LABELS:
                found.append(FoundEntity(EntityType.QUANTITY, entity.text))
        found.extend(FoundEntity(EntityType.SPEC_VALUE, match.group(0)) for match in self._spec_value.finditer(text))
        return list(dict.fromkeys(found))

    def sentences(self, text: str) -> list[str]:
        """Sentences of `text` as split by the pipeline."""
        return [sentence.text.strip() for sentence in self._pipeline()(text).sents if sentence.text.strip()]

    def modal_verb_of(self, sentence: str, modal_phrases: tuple[str, ...]) -> str | None:
        """The first configured modal phrase in `sentence` (lower case), or None. Implements FR-2.2."""
        lowered = sentence.lower()
        positions = [
            (match.start(), phrase)
            for phrase in modal_phrases
            if (match := re.search(rf"\b{re.escape(phrase)}\b", lowered)) is not None
        ]
        return min(positions)[1] if positions else None

    def date_expressions(self, text: str) -> list[str]:
        """DATE and TIME entity texts found by the statistical model (empty without NER). Implements FR-1.9."""
        return [entity.text for entity in self._pipeline()(text).ents if entity.label_ in _DATE_LABELS]

    def governed_verb_lemmas(self, text: str) -> set[str]:
        """Lemmas of verbs that govern an object in the dependency parse (empty without a parser). Implements FR-1.5."""
        nlp = self._pipeline()
        if not nlp.has_pipe("parser"):
            return set()
        return {
            token.lemma_.lower()
            for token in nlp(text)
            if token.pos_ == "VERB" and any(child.dep_ in _OBJECT_DEPENDENCIES for child in token.children)
        }

    @staticmethod
    def _quantity_before(doc: Any, entity: Any) -> int | None:
        if entity.start == 0:
            return None
        previous = doc[entity.start - 1]
        return int(previous.text) if previous.text.isdigit() else None

    def _pipeline(self) -> Any:
        if self._nlp is None:
            self._nlp = self._nlp_loader()
        return self._nlp
