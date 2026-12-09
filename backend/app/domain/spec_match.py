"""A specification parameter found for a constraint (FR-3.3)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SpecMatch:
    """The parameter of a specification that answers a constraint.

    `value` is already converted to the constraint's unit when it is numeric.
    Implements FR-3.3.
    """

    key: str
    label: str
    value: float | bool | str
    raw: str
    is_optional: bool
    page: int | None
