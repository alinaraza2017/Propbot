"""A small spaCy pipeline for tests: tokenizer, sentencizer and the PropBot EntityRuler."""

from pathlib import Path
from typing import Any

import spacy

from app.ai.spacy_pipeline_factory import SpacyPipelineFactory
from app.infrastructure.rule_config import RuleConfig


def blank_spacy_loader(config_dir: Path) -> Any:
    """Return a loader of a blank English pipeline with the configured entity patterns (no trained model)."""

    def load() -> Any:
        nlp = spacy.blank("en")
        nlp.add_pipe("sentencizer")
        return SpacyPipelineFactory(RuleConfig(config_dir).entity_patterns()).extend(nlp)

    return load
