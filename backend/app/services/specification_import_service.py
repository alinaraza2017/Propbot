"""Loads the internal specification database (D10)."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import ValidationFailedError
from app.domain.proposed_model import ProposedModel
from app.domain.spec_source import SpecSource
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable
from app.infrastructure.repositories.proposed_model_repository import ProposedModelRepository
from app.infrastructure.specification_record import SpecificationRecord

DATABASE_CONFIDENCE = "database"


class SpecificationImportService:
    """Creates or replaces an organisation's database models from records prepared by the team.

    Database parameters count as confirmed, so W-13 shows them without a
    confirmation step (loadFromDatabase()). Implements FR-3.2, FR-12.2.
    """

    def __init__(self, session: Session, org_id: uuid.UUID, unit_table: UnitTable) -> None:
        """Bind the service to a session, the target organisation and the unit table."""
        self._session = session
        self._org_id = org_id
        self._unit_table = unit_table
        self._models = ProposedModelRepository(session, org_id)

    def import_records(self, records: list[SpecificationRecord]) -> int:
        """Store every record and return the number of models written; nothing is stored if one is invalid."""
        for record in records:
            parameters = {
                Specification.parameter_key(entry["label"]): self._entry(record, entry) for entry in record.parameters
            }
            model = self._models.find(record.vendor, record.model_number) or self._models.add(
                ProposedModel(org_id=self._org_id, vendor=record.vendor, model_number=record.model_number)
            )
            model.category = record.category
            model.spec_source = SpecSource.DATABASE
            model.spec_parameters = parameters
            model.spec_confirmed = bool(parameters)
            model.datasheet_path = None
        self._session.commit()
        return len(records)

    def _entry(self, record: SpecificationRecord, entry: dict) -> dict:
        unit = entry["unit"]
        if unit and self._unit_table.unit_of(unit) is None:
            raise ValidationFailedError(
                f"{record.vendor} {record.model_number}: unknown unit '{unit}' for '{entry['label']}'."
            )
        return {**entry, "page": None, "confidence": DATABASE_CONFIDENCE, "is_confirmed": True}
