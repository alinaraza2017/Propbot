"""Editable wording rules of the constraint parser (D7)."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ConstraintRules:
    """Operator phrases, boolean cues and features, and parameter stopwords.

    Loaded from `config/constraint_rules.json` so the wording can be tuned
    without code changes (OPS-5). Implements FR-3.3.
    """

    operator_phrases: dict[str, list[str]]
    boolean_cues: list[str]
    boolean_features: dict[str, list[str]]
    parameter_stopwords: list[str] = field(default_factory=list)
    max_parameter_words: int = 4
