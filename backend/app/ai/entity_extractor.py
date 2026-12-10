"""Entities, sentences, modal verbs, dates and governed verbs with spaCy (FR-1.4, FR-1.5, FR-2.2)."""

import re
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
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
        self._docs: dict[str, Any] | None = None
        # One spaCy pipeline is shared by background parsing and checklist requests; it is not thread-safe.
        self._lock = threading.RLock()
        self._spec_value = re.compile(rf"\b\d+(?:[.,]\d+)?\s*(?:{unit_table.alias_pattern})(?![A-Za-z])", re.IGNORECASE)

    def extract_entities(self, text: str) -> list[FoundEntity]:
        """Equipment, protocols, quantities and specification values in `text`, without duplicates."""
        doc = self._parse(text)
        found: list[FoundEntity] = []
        for entity in doc.ents:
            if entity.label_ in _RULER_LABELS:
                found.append(FoundEntity(EntityType(entity.label_), entity.text, self._quantity_before(doc, entity)))
            elif entity.label_ in _NUMBER_LABELS:
                found.append(FoundEntity(EntityType.QUANTITY, entity.text))
        found.extend(FoundEntity(EntityType.SPEC_VALUE, match.group(0)) for match in self._spec_value.finditer(text))
        return list(dict.fromkeys(found))

    def sentences_with_modal(self, text: str, modal_phrases: tuple[str, ...]) -> list[tuple[str, str | None]]:
        """Sentences of `text` (spaces collapsed) with their first modal phrase or None. Implements FR-1.10.

        The modal tags come from the one parse of the whole text, so no sentence is parsed a second time (PER-1).
        """
        has_tagger = self._pipeline().has_pipe("tagger")
        found: list[tuple[str, str | None]] = []
        for sentence in self._parse(text).sents:
            words = " ".join(sentence.text.split())
            if words:
                tagged = {token.lower_ for token in sentence if token.tag_ == "MD"} if has_tagger else None
                found.append((words, self._first_modal(words, modal_phrases, tagged)))
        return found

    def modal_verb_of(self, sentence: str, modal_phrases: tuple[str, ...]) -> str | None:
        """The first configured modal phrase of `sentence` (lower case), or None. Implements FR-2.2."""
        return self._first_modal(sentence, modal_phrases, self._tagged_modals(sentence))

    def load(self) -> None:
        """Load the spaCy pipeline now instead of on first use. Implements PER-1."""
        self._pipeline()

    @contextmanager
    def shared_parses(self) -> Iterator[None]:
        """Inside the block every distinct text is parsed only once, then the parses are dropped (PER-1).

        The extraction branches of one RFP read the same sections, so they share one parse per section.
        """
        with self._lock:
            self._docs = {}
        try:
            yield
        finally:
            with self._lock:
                self._docs = None

    def date_expressions(self, text: str) -> list[str]:
        """DATE and TIME entity texts found by the statistical model (empty without NER). Implements FR-1.9."""
        return [entity.text for entity in self._parse(text).ents if entity.label_ in _DATE_LABELS]

    def governed_verb_lemmas(self, text: str) -> set[str]:
        """Lemmas of verbs that govern an object in the dependency parse (empty without a parser). Implements FR-1.5."""
        nlp = self._pipeline()
        if not nlp.has_pipe("parser"):
            return set()
        return {
            token.lemma_.lower()
            for token in self._parse(text)
            if token.pos_ == "VERB" and any(child.dep_ in _OBJECT_DEPENDENCIES for child in token.children)
        }

    @staticmethod
    def _first_modal(sentence: str, modal_phrases: tuple[str, ...], tagged: set[str] | None) -> str | None:
        # With a tagger, single-word modals count only where spaCy tags them as modal verbs (tag MD), so
        # "may" in "in May 2026" is ignored; multi-word phrases ("is required to") are matched as text.
        lowered = sentence.lower()
        positions = [
            (match.start(), phrase)
            for phrase in modal_phrases
            if (match := re.search(rf"\b{re.escape(phrase)}\b", lowered)) is not None
            and (tagged is None or " " in phrase or phrase in tagged)
        ]
        return min(positions)[1] if positions else None

    def _tagged_modals(self, sentence: str) -> set[str] | None:
        if not self._pipeline().has_pipe("tagger"):
            return None
        return {token.lower_ for token in self._parse(sentence) if token.tag_ == "MD"}

    @staticmethod
    def _quantity_before(doc: Any, entity: Any) -> int | None:
        if entity.start == 0:
            return None
        previous = doc[entity.start - 1]
        return int(previous.text) if previous.text.isdigit() else None

    def _parse(self, text: str) -> Any:
        with self._lock:
            if self._docs is None:
                return self._pipeline()(text)
            if text not in self._docs:
                self._docs[text] = self._pipeline()(text)
            return self._docs[text]

    def _pipeline(self) -> Any:
        with self._lock:
            if self._nlp is None:
                self._nlp = self._nlp_loader()
            return self._nlp
