"""Unit table used to normalise constraint and specification values (D7)."""

import re
from collections.abc import Mapping

from app.domain.unit_definition import UnitDefinition


class UnitTable:
    """Knows every accepted unit alias, its dimension and its conversion factor.

    The content comes from `config/unit_table.json`; this class holds only rules.
    Implements FR-3.3.
    """

    def __init__(
        self, units: Mapping[str, UnitDefinition], aliases: Mapping[str, str], default_operators: Mapping[str, str]
    ) -> None:
        """Keep units by symbol, lower-case aliases by text and default operators by dimension."""
        self._units = dict(units)
        self._aliases = {alias.lower(): symbol for alias, symbol in aliases.items()}
        self._default_operators = dict(default_operators)
        self._base_units = {unit.dimension: unit for unit in self._units.values() if unit.factor == 1}
        ordered = sorted(self._aliases, key=len, reverse=True)
        self._alias_pattern = "|".join(re.escape(alias) for alias in ordered) or r"(?!x)x"

    @property
    def alias_pattern(self) -> str:
        """Regular-expression alternation of every alias, longest first."""
        return self._alias_pattern

    def unit_of(self, text: str) -> UnitDefinition | None:
        """Return the unit written as `text` (any alias, any case), or None."""
        symbol = self._aliases.get(text.strip().lower())
        return self._units.get(symbol) if symbol else None

    def convert(self, value: float, from_unit: UnitDefinition, to_unit: UnitDefinition) -> float | None:
        """Convert between two units of the same dimension; None when the dimensions differ."""
        if from_unit.dimension != to_unit.dimension:
            return None
        return value * from_unit.factor / to_unit.factor

    def base_unit(self, unit: UnitDefinition) -> UnitDefinition:
        """The unit with factor 1 of the same dimension (e.g. Mbps for Gbps)."""
        return self._base_units.get(unit.dimension, unit)

    def default_operator(self, dimension: str) -> str:
        """Operator assumed when the requirement names none (e.g. '<=' for latency)."""
        return self._default_operators.get(dimension, ">=")
