"""Converts the verified rows of the drafted table to the import file of `import-specifications`."""

from collections.abc import Sequence
from pathlib import Path
from typing import Final

from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.benchmark_data.specification_table import SpecificationRow

IMPORT_COLUMNS: Final = ("vendor", "model_number", "category", "parameter", "value", "unit", "is_optional")
_OPTIONAL_MARK: Final = "optional"


class VerifiedSpecificationExporter:
    """Writes only rows the team marked `verified`; a row whose condition mentions an optional item is optional.

    vendor = oem, model_number = model_name, category = equipment_type, so that the file can be imported
    with `python -m app.cli import-specifications` (D10). Supports FR-3.2.
    """

    def export(self, rows: Sequence[SpecificationRow], output: Path) -> int:
        """Write the verified rows to `output` and return how many there are."""
        verified = [row for row in rows if row.is_verified]
        BenchmarkCsv.write(output, IMPORT_COLUMNS, (self._import_row(row) for row in verified))
        return len(verified)

    @staticmethod
    def _import_row(row: SpecificationRow) -> tuple[str, ...]:
        values = row.values
        is_optional = _OPTIONAL_MARK in values["condition"].lower()
        return (
            values["oem"],
            values["model_name"],
            values["equipment_type"],
            values["parameter"],
            values["value"],
            values["unit"],
            str(is_optional).lower(),
        )
