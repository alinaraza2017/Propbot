"""An entity found in RFP text (FR-1.4)."""

from dataclasses import dataclass

from app.domain.entity_type import EntityType


@dataclass(frozen=True)
class FoundEntity:
    """Entity type, its text and, for equipment, the quantity written before it. Implements FR-1.4."""

    entity_type: EntityType
    value: str
    quantity: int | None = None
