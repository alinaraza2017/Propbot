"""Where a specification comes from (FR-3.2)."""

from enum import StrEnum


class SpecSource(StrEnum):
    """Internal specification database or uploaded OEM datasheet. Implements FR-3.2."""

    DATABASE = "database"
    DATASHEET = "datasheet"
