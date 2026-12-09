"""One unit of the unit table (D7)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class UnitDefinition:
    """A unit symbol, the dimension it measures and its factor to the dimension's base unit.

    Implements FR-3.3 (unit normalisation).
    """

    symbol: str
    dimension: str
    factor: float
