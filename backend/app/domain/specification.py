"""Specification of a proposed model (FR-3.2); stored as JSONB of ProposedModel (Table 3.6)."""

import re
from collections.abc import Mapping
from typing import Any, Final

from app.core.errors import ValidationFailedError
from app.domain.spec_match import SpecMatch
from app.domain.spec_source import SpecSource
from app.domain.unit_definition import UnitDefinition
from app.domain.unit_table import UnitTable

_WORD: Final = re.compile(r"[a-z0-9]+")
_NAME_STOPWORDS: Final = frozenset({"of", "the", "and", "for", "per", "with", "a", "an", "to", "in", "on"})


class Specification:
    """The confirmed parameter table of a model, with lookup by parameter and unit.

    Each parameter is a dict with label, value, unit, page, confidence,
    is_confirmed and is_optional. Implements FR-3.2, FR-3.3.
    """

    def __init__(self, source: SpecSource, parameters: Mapping[str, Mapping[str, Any]]) -> None:
        """Wrap the stored parameter table."""
        self._source = source
        self._parameters = {key: dict(entry) for key, entry in parameters.items()}

    @property
    def source(self) -> SpecSource:
        """Internal database or datasheet."""
        return self._source

    @property
    def parameters(self) -> dict[str, dict[str, Any]]:
        """A copy of the parameter table for storage."""
        return {key: dict(entry) for key, entry in self._parameters.items()}

    @property
    def is_confirmed(self) -> bool:
        """True when every parameter is confirmed; only then may the specification be used (FR-3.2)."""
        return bool(self._parameters) and all(entry.get("is_confirmed") for entry in self._parameters.values())

    @staticmethod
    def parameter_key(label: str) -> str:
        """Normalised key of a parameter label, e.g. 'PoE budget' -> 'poe_budget'."""
        return "_".join(_WORD.findall(label.lower()))

    def update_parameter(self, key: str, value: str | float | bool, unit: str | None) -> None:
        """Apply the engineer's correction of an extracted value (W-13 'Edit value')."""
        entry = self._entry(key)
        entry["value"] = value
        entry["unit"] = unit
        entry["is_confirmed"] = False

    def confirm_parameter(self, key: str) -> None:
        """Mark one extracted parameter as checked by the engineer. Implements FR-3.2."""
        self._entry(key)["is_confirmed"] = True

    def confirm(self) -> None:
        """Confirm every parameter ('Confirm all' on W-13). Implements FR-3.2."""
        if not self._parameters:
            raise ValidationFailedError("The specification has no parameters to confirm.")
        for entry in self._parameters.values():
            entry["is_confirmed"] = True

    def value_of(self, parameter: str, unit: str | None, unit_table: UnitTable) -> SpecMatch | None:
        """Return the parameter that best answers `parameter`, in `unit` when numeric. Implements FR-3.3.

        Numeric constraints only match parameters of the same dimension; among them
        the best name overlap wins, and a single parameter of that dimension is used
        even without name overlap. Boolean constraints match on name overlap only.
        """
        wanted_unit = unit_table.unit_of(unit) if unit else None
        candidates = [
            (key, entry) for key, entry in self._parameters.items() if self._fits(entry, wanted_unit, unit_table)
        ]
        scored = sorted(((self._overlap(parameter, entry["label"]), key) for key, entry in candidates), reverse=True)
        if not scored:
            return None
        best_score, best_key = scored[0]
        if best_score == 0 and not (wanted_unit and len(scored) == 1):
            return None
        return self._match(best_key, wanted_unit, unit_table)

    def passages(self) -> list[str]:
        """Parameter rows written as text, used as evidence passages when no datasheet text exists (FR-3.9)."""
        return [f"{entry['label']}: {Specification.value_text(entry)}" for entry in self._parameters.values()]

    @staticmethod
    def value_text(entry: Mapping[str, Any]) -> str:
        """Value and unit as written for people, e.g. "640 Gbps" rather than "640.0 Gbps"."""
        value = entry["value"]
        shown = f"{value:g}" if isinstance(value, float) else str(value)
        return f"{shown} {entry.get('unit') or ''}".strip()

    def _entry(self, key: str) -> dict[str, Any]:
        if key not in self._parameters:
            raise ValidationFailedError(f"Unknown specification parameter '{key}'.")
        return self._parameters[key]

    @staticmethod
    def _fits(entry: Mapping[str, Any], wanted_unit: UnitDefinition | None, unit_table: UnitTable) -> bool:
        if wanted_unit is None:
            return True
        own_unit = unit_table.unit_of(entry.get("unit") or "")
        return own_unit is not None and own_unit.dimension == wanted_unit.dimension and _is_number(entry["value"])

    def _match(self, key: str, wanted_unit: UnitDefinition | None, unit_table: UnitTable) -> SpecMatch:
        entry = self._parameters[key]
        value = entry["value"]
        if wanted_unit is not None:
            value = unit_table.convert(float(value), unit_table.unit_of(entry["unit"]), wanted_unit)
        raw = Specification.value_text(entry)
        return SpecMatch(key, entry["label"], value, raw, bool(entry.get("is_optional")), entry.get("page"))

    @staticmethod
    def _overlap(left: str, right: str) -> float:
        left_words = _significant_words(left)
        right_words = _significant_words(right)
        if not left_words or not right_words:
            return 0.0
        return len(left_words & right_words) / len(left_words | right_words)


def _significant_words(text: str) -> set[str]:
    return {word.rstrip("s") for word in _WORD.findall(text.lower()) if word not in _NAME_STOPWORDS}


def _is_number(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    try:
        float(value)
    except (TypeError, ValueError):
        return False
    return True
