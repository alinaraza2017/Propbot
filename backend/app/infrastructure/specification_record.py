"""One model read from a specification import file (D10)."""

from dataclasses import dataclass, field
from typing import Any, Final

from app.core.errors import ValidationFailedError
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable

DATABASE_CONFIDENCE: Final = "database"


@dataclass
class SpecificationRecord:
    """Vendor, model number, category and parameter rows of one model. Implements FR-3.2."""

    vendor: str
    model_number: str
    category: str
    parameters: list[dict[str, Any]] = field(default_factory=list)

    def database_parameters(self, unit_table: UnitTable) -> dict[str, dict[str, Any]]:
        """Parameter entries keyed like a Specification, confirmed because they come from the database.

        Raises ValidationFailedError when a unit is not in the unit table. Implements FR-3.2 (D10).
        """
        return {
            Specification.parameter_key(entry["label"]): self._entry(entry, unit_table) for entry in self.parameters
        }

    def _entry(self, entry: dict[str, Any], unit_table: UnitTable) -> dict[str, Any]:
        unit = entry["unit"]
        if unit and unit_table.unit_of(unit) is None:
            raise ValidationFailedError(
                f"{self.vendor} {self.model_number}: unknown unit '{unit}' for '{entry['label']}'."
            )
        return {**entry, "page": None, "confidence": DATABASE_CONFIDENCE, "is_confirmed": True}
