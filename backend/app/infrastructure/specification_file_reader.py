"""Reads the internal specification database files prepared by the team (D10)."""

import csv
import io
import json
from collections.abc import Callable
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final

from app.core.errors import ValidationFailedError
from app.infrastructure.specification_record import SpecificationRecord

_CSV_COLUMNS: Final = ("vendor", "model_number", "category", "parameter", "value", "unit", "is_optional")
_TRUE_TEXT: Final = frozenset({"true", "yes", "1", "y"})


class SpecificationFileReader:
    """Turns a JSON or CSV specification file into records.

    JSON: a list of {vendor, model_number, category, parameters: [{label, value, unit, is_optional}]}.
    CSV: one parameter per row with the columns vendor, model_number, category,
    parameter, value, unit, is_optional. Implements FR-3.2.
    """

    def __init__(self) -> None:
        """Map file extensions to their parsers."""
        self._parsers: MappingProxyType[str, Callable[[str], list[SpecificationRecord]]] = MappingProxyType(
            {".json": self._json, ".csv": self._csv}
        )

    def read(self, path: Path) -> list[SpecificationRecord]:
        """All models of the file; refuses unknown file types."""
        parser = self._parsers.get(path.suffix.lower())
        if parser is None:
            raise ValidationFailedError("Specification files must be .json or .csv.")
        return parser(path.read_text(encoding="utf-8-sig"))

    @staticmethod
    def _json(text: str) -> list[SpecificationRecord]:
        return [
            SpecificationRecord(
                str(entry["vendor"]),
                str(entry["model_number"]),
                str(entry.get("category", "")),
                [SpecificationFileReader._parameter(parameter) for parameter in entry.get("parameters", [])],
            )
            for entry in json.loads(text)
        ]

    @staticmethod
    def _csv(text: str) -> list[SpecificationRecord]:
        reader = csv.DictReader(io.StringIO(text))
        missing = set(_CSV_COLUMNS[:5]) - set(reader.fieldnames or [])
        if missing:
            raise ValidationFailedError(f"The CSV file lacks the columns {', '.join(sorted(missing))}.")
        records: dict[tuple[str, str], SpecificationRecord] = {}
        for row in reader:
            key = (row["vendor"].strip(), row["model_number"].strip())
            record = records.setdefault(key, SpecificationRecord(*key, row["category"].strip()))
            record.parameters.append(
                SpecificationFileReader._parameter(
                    {
                        "label": row["parameter"],
                        "value": row["value"],
                        "unit": row.get("unit"),
                        "is_optional": (row.get("is_optional") or "").strip().lower() in _TRUE_TEXT,
                    }
                )
            )
        return list(records.values())

    @staticmethod
    def _parameter(entry: dict[str, Any]) -> dict[str, Any]:
        return {
            "label": str(entry["label"]).strip(),
            "value": SpecificationFileReader._typed(entry["value"]),
            "unit": (str(entry.get("unit") or "").strip() or None),
            "is_optional": bool(entry.get("is_optional", False)),
        }

    @staticmethod
    def _typed(value: Any) -> Any:
        if isinstance(value, bool | int | float):
            return value
        text = str(value).strip()
        try:
            return float(text.replace(",", ""))
        except ValueError:
            return text
