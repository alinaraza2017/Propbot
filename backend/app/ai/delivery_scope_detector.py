"""Delivery scope detection by keyword matching and dependency parsing (FR-1.5)."""

import re
from collections.abc import Mapping, Sequence

from app.ai.entity_extractor import EntityExtractor
from app.ai.scope_cues import ScopeCues


class DeliveryScopeDetector:
    """Finds which of supply, deploy, configure and migrate the technical text asks for.

    A scope is detected when one of its keyword phrases occurs, or when the
    dependency parse shows one of its verbs governing an object (e.g. "install
    the routers"). Implements FR-1.5.
    """

    def __init__(self, cues: Mapping[str, ScopeCues], entity_extractor: EntityExtractor) -> None:
        """Keep the cues per scope (in configuration order) and the spaCy wrapper."""
        self._cues = dict(cues)
        self._entity_extractor = entity_extractor

    def detect(self, technical_texts: Sequence[str]) -> list[str]:
        """Scopes found in the technical section texts, in configuration order. Implements FR-1.5."""
        texts = [text for text in technical_texts if text.strip()]
        if not texts:
            return []
        lowered = "\n".join(texts).lower()
        # Parsed per section, so the parses made for entity extraction are reused (PER-1).
        verbs = set().union(*(self._entity_extractor.governed_verb_lemmas(text) for text in texts))
        return [scope for scope, cues in self._cues.items() if cues.verbs & verbs or self._has_phrase(lowered, cues)]

    @staticmethod
    def _has_phrase(lowered: str, cues: ScopeCues) -> bool:
        return any(re.search(rf"\b{re.escape(phrase.lower())}\b", lowered) for phrase in cues.phrases)
