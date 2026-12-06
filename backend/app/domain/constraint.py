"""Constraint entity (Figure 3.23, table constraints)."""

import uuid
from collections.abc import Callable
from types import MappingProxyType
from typing import Final

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.rating import Rating
from app.domain.rule_outcome import RuleOutcome
from app.domain.spec_match import SpecMatch
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable

BOOLEAN_OPERATOR: Final = "boolean"
_TRUE_WORDS: Final = frozenset(
    {"yes", "true", "supported", "support", "native", "included", "standard", "available", "y"}
)
_OPTIONAL_WORDS: Final = ("optional", "licence", "license", "add-on", "module")


def _gap_at_least(actual: float, required: float) -> float:
    return (required - actual) / abs(required) if required else required - actual


def _gap_at_most(actual: float, required: float) -> float:
    return (actual - required) / abs(required) if required else actual - required


def _gap_equal(actual: float, required: float) -> float:
    return abs(actual - required) / abs(required) if required else abs(actual)


_GAPS: Final[MappingProxyType[str, Callable[[float, float], float]]] = MappingProxyType(
    {">=": _gap_at_least, "<=": _gap_at_most, "=": _gap_equal}
)
_SYMBOLS: Final = MappingProxyType({">=": "≥", "<=": "≤", "=": "="})


class Constraint(Base):
    """A numeric or boolean requirement as parameter, operator, value and unit.

    `evaluate` applies the FR-3.3 business rule: FC when satisfied; PC when a
    numeric value falls short by at most the tolerance or the requirement is met
    only through an optional module or licence; NC otherwise or when the
    parameter is missing. Implements FR-3.3.
    """

    __tablename__ = "constraints"

    requirement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("requirements.requirement_id"), primary_key=True)
    parameter: Mapped[str] = mapped_column(String(120), nullable=False)
    operator: Mapped[str] = mapped_column(String(8), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="")

    @property
    def is_boolean(self) -> bool:
        """True for a yes/no requirement."""
        return self.operator == BOOLEAN_OPERATOR

    def normalise(self, unit_table: UnitTable) -> "Constraint":
        """Return a copy whose value is in the base unit of its dimension (e.g. Gbps -> Mbps)."""
        unit = unit_table.unit_of(self.unit)
        if self.is_boolean or unit is None:
            return Constraint(parameter=self.parameter, operator=self.operator, value=self.value, unit=self.unit)
        base = unit_table.base_unit(unit)
        value = unit_table.convert(self.value, unit, base)
        return Constraint(parameter=self.parameter, operator=self.operator, value=value, unit=base.symbol)

    def evaluate(self, specification: Specification, unit_table: UnitTable, tolerance: float) -> RuleOutcome:
        """Rate the specification against this constraint (Figure 3.31). Implements FR-3.3, FR-3.10."""
        if self.is_boolean:
            return self._evaluate_boolean(specification, unit_table)
        normalised = self.normalise(unit_table)
        match = specification.value_of(normalised.parameter, normalised.unit, unit_table)
        if match is None:
            return self._missing()
        gap = _GAPS[normalised.operator](float(match.value), normalised.value)
        rating = Rating.FC if gap <= 0 else Rating.PC if gap <= tolerance else Rating.NC
        return self._outcome(rating, match, gap, tolerance)

    def describe(self) -> str:
        """Human-readable form, e.g. '≥ 480 Gbps'."""
        if self.is_boolean:
            return f"{self.parameter} supported"
        return f"{_SYMBOLS[self.operator]} {self.value:g} {self.unit}".strip()

    def _evaluate_boolean(self, specification: Specification, unit_table: UnitTable) -> RuleOutcome:
        match = specification.value_of(self.parameter, None, unit_table)
        if match is None:
            return self._missing()
        text = str(match.value).strip().lower()
        if match.is_optional or any(word in text for word in _OPTIONAL_WORDS):
            return RuleOutcome(
                Rating.PC, f"'{self.parameter}' is met only through an optional module or licence.", _evidence(match)
            )
        is_true = match.value is True or text in _TRUE_WORDS or _is_positive_number(text)
        if is_true:
            return RuleOutcome(Rating.FC, f"'{self.parameter}' is supported by the model.", _evidence(match))
        return RuleOutcome(Rating.NC, f"'{self.parameter}' is not supported by the model.", _evidence(match))

    def _missing(self) -> RuleOutcome:
        return RuleOutcome(Rating.NC, f"Parameter '{self.parameter}' is missing from the specification.", None)

    def _outcome(self, rating: Rating, match: SpecMatch, gap: float, tolerance: float) -> RuleOutcome:
        required = f"Required {self.describe()}; the model provides {match.raw}."
        if rating is Rating.FC and match.is_optional:
            return RuleOutcome(
                Rating.PC, f"{required} Met only through an optional module or licence.", _evidence(match)
            )
        notes = {
            Rating.FC: "Constraint satisfied.",
            Rating.PC: f"Short by {gap:.1%}, within the {tolerance:.0%} tolerance.",
            Rating.NC: f"Short by {gap:.1%}, beyond the {tolerance:.0%} tolerance.",
        }
        return RuleOutcome(rating, f"{required} {notes[rating]}", _evidence(match))


def _evidence(match: SpecMatch) -> str:
    page = f" (datasheet p.{match.page})" if match.page else ""
    return f"Specification: {match.label} = {match.raw}{page}"


def _is_positive_number(text: str) -> bool:
    try:
        return float(text) > 0
    except ValueError:
        return False
