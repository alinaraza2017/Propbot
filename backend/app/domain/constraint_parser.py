"""Rule-based conversion of requirement text into a constraint (D7)."""

import re
from typing import Final

from app.domain.constraint import BOOLEAN_OPERATOR, Constraint
from app.domain.constraint_rules import ConstraintRules
from app.domain.unit_table import UnitTable

_NUMBER: Final = r"(?P<value>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_WORD: Final = re.compile(r"[A-Za-z][A-Za-z0-9/+\-]*")
_CLAUSE_END: Final = re.compile(r"[,.;:()\[\]]")
_OPERATOR_WINDOW_CHARS: Final = 40


class ConstraintParser:
    """Finds parameter, operator, value and unit in a requirement sentence with patterns.

    No language model is used (D7). When neither a numeric value with a known
    unit nor a configured boolean feature is found, the requirement stays
    descriptive. Implements FR-3.3.
    """

    def __init__(self, unit_table: UnitTable, rules: ConstraintRules) -> None:
        """Compile the value, operator and boolean patterns from the configuration."""
        self._unit_table = unit_table
        self._rules = rules
        self._value_pattern = re.compile(
            rf"{_NUMBER}\s*(?P<unit>{unit_table.alias_pattern})(?![A-Za-z])", re.IGNORECASE
        )
        self._operators = [
            (
                operator,
                re.compile(
                    rf"(?:{'|'.join(re.escape(p) for p in sorted(phrases, key=len, reverse=True))})\s*$", re.IGNORECASE
                ),
            )
            for operator, phrases in rules.operator_phrases.items()
        ]
        # The same phrases anywhere in a clause, for "minimum cooling capacity of 25 kW". Worded phrases only.
        self._distant_operators = [
            (operator, re.compile(rf"(?<![a-z])(?:{'|'.join(worded)})(?![a-z])", re.IGNORECASE))
            for operator, phrases in rules.operator_phrases.items()
            if (worded := [re.escape(p) for p in sorted(phrases, key=len, reverse=True) if p[0].isalpha()])
        ]
        self._boolean_cue = re.compile("|".join(rules.boolean_cues), re.IGNORECASE) if rules.boolean_cues else None
        self._stopwords = frozenset(word.lower() for word in rules.parameter_stopwords)

    def parse(self, text: str) -> Constraint | None:
        """Return the constraint of `text`, or None for a descriptive requirement. Implements FR-3.3."""
        return self._parse_numeric(text) or self._parse_boolean(text)

    def _parse_numeric(self, text: str) -> Constraint | None:
        match = self._value_pattern.search(text)
        if match is None:
            return None
        unit = self._unit_table.unit_of(match.group("unit"))
        before = text[: match.start()]
        operator, operator_start = self._operator_before(before)
        parameter = None
        if operator is None:
            operator, parameter = self._distant_operator(before)
        if operator is None:
            operator = self._unit_table.default_operator(unit.dimension)
        if parameter is None:
            parameter = self._parameter_after(text[match.end() :]) if operator_start is None else None
            parameter = parameter or self._parameter_before(before[:operator_start] if operator_start else before)
        value = float(match.group("value").replace(",", ""))
        return Constraint(parameter=parameter or unit.dimension, operator=operator, value=value, unit=unit.symbol)

    def _parse_boolean(self, text: str) -> Constraint | None:
        if self._boolean_cue is None or not self._boolean_cue.search(text):
            return None
        lowered = text.lower()
        for feature, phrases in self._rules.boolean_features.items():
            if any(re.search(rf"(?<![a-z]){re.escape(phrase.lower())}(?![a-z])", lowered) for phrase in phrases):
                return Constraint(parameter=feature, operator=BOOLEAN_OPERATOR, value=1.0, unit="")
        return None

    def _operator_before(self, before: str) -> tuple[str | None, int | None]:
        window = before[-_OPERATOR_WINDOW_CHARS:].rstrip()
        offset = len(before) - len(before[-_OPERATOR_WINDOW_CHARS:])
        for operator, pattern in self._operators:
            found = pattern.search(window)
            if found:
                return operator, offset + found.start()
        return None, None

    def _distant_operator(self, before: str) -> tuple[str | None, str | None]:
        """The last operator phrase of the value's clause and the words between it and the value."""
        clause = _CLAUSE_END.split(before)[-1]
        found = [
            (match.end(), operator)
            for operator, pattern in self._distant_operators
            for match in pattern.finditer(clause)
        ]
        if not found:
            return None, None
        end, operator = max(found)
        words = [word for word in _WORD.findall(clause[end:]) if word.lower() not in self._stopwords]
        if len(words) > self._rules.max_parameter_words:
            return None, None
        return operator, " ".join(words).lower() or None

    def _parameter_after(self, after: str) -> str | None:
        clause = _CLAUSE_END.split(after, maxsplit=1)[0]
        words = self._meaningful(_WORD.findall(clause)[: self._rules.max_parameter_words])
        return " ".join(words).lower() or None

    def _parameter_before(self, before: str) -> str | None:
        clause = _CLAUSE_END.split(before)[-1]
        words = _WORD.findall(clause)
        cut = max((index for index, word in enumerate(words) if word.lower() in self._stopwords), default=-1)
        tail = self._meaningful(words[cut + 1 :][-self._rules.max_parameter_words :])
        return " ".join(tail).lower() or None

    def _meaningful(self, words: list[str]) -> list[str]:
        kept: list[str] = []
        for word in words:
            if word.lower() in self._stopwords or self._unit_table.unit_of(word):
                break
            kept.append(word)
        return kept
