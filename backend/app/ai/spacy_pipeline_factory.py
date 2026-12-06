"""Builds the spaCy pipeline with the PropBot EntityRuler (D5)."""

from typing import Any

from app.domain.entity_type import EntityType


class SpacyPipelineFactory:
    """Loads en_core_web_trf and adds an EntityRuler with the equipment and protocol phrases of
    `config/equipment_patterns.json` (case-insensitive token patterns). Implements FR-1.4, SI-5.
    """

    def __init__(self, patterns: dict[EntityType, tuple[str, ...]]) -> None:
        """Keep the phrase lists per entity type."""
        self._patterns = patterns

    def load(self, model_name: str) -> Any:
        """Load the installed spaCy model and add the ruler."""
        # Imported here so processes that never parse an RFP do not load the transformer model.
        import spacy

        return self.extend(spacy.load(model_name))

    def extend(self, nlp: Any) -> Any:
        """Add the EntityRuler to `nlp` (before the statistical NER when present) and return it."""
        options = {"before": "ner"} if nlp.has_pipe("ner") else {}
        ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True}, **options)
        ruler.add_patterns(
            [
                {"label": entity_type.value, "pattern": [{"LOWER": word.lower()} for word in phrase.split()]}
                for entity_type, phrases in self._patterns.items()
                for phrase in phrases
            ]
        )
        return nlp
