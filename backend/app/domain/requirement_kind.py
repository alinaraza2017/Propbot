"""How a requirement is rated (FR-3.3, FR-3.9)."""

from enum import StrEnum


class RequirementKind(StrEnum):
    """Numeric and boolean requirements are rated by rule, descriptive ones by evidence.

    Implements FR-3.3, FR-3.9.
    """

    NUMERIC = "numeric"
    BOOLEAN = "boolean"
    DESCRIPTIVE = "descriptive"
