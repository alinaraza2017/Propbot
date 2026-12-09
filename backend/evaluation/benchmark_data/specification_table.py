"""Columns and reading of the drafted specification table (data/specs/specifications.csv)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from evaluation.benchmark_csv import BenchmarkCsv

SPECIFICATION_COLUMNS: Final = (
    "model_id",
    "oem",
    "model_name",
    "equipment_type",
    "parameter",
    "value",
    "unit",
    "condition",
    "source_file",
    "page",
    "verified",
    "evidence",
)
VERIFIED_VALUES: Final = frozenset({"yes", "true", "y", "1"})


@dataclass(frozen=True)
class SpecificationRow:
    """One drafted specification: a value of a model, the datasheet page it is read from and a quotation."""

    values: dict[str, str]

    @property
    def is_verified(self) -> bool:
        """True when the team marked the row as checked against the datasheet."""
        return self.values["verified"].lower() in VERIFIED_VALUES

    @property
    def label(self) -> str:
        """Model and parameter, for messages."""
        return f"{self.values['model_name']} / {self.values['parameter']}"


class SpecificationTable:
    """Reads the drafted specification CSV. Supports the datasheet import of FR-3.2 (D10) and QUA-3."""

    @staticmethod
    def read(path: Path) -> list[SpecificationRow]:
        """All rows of `path`; raise ValidationFailedError when a column is missing."""
        return [SpecificationRow(row) for row in BenchmarkCsv.read(path, SPECIFICATION_COLUMNS)]
