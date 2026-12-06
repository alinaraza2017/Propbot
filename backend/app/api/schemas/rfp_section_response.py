"""A classified RFP section with its entities (W-06, W-07)."""

import uuid

from pydantic import BaseModel

from app.api.schemas.extracted_entity_response import ExtractedEntityResponse
from app.domain.rfp_section import RFPSection
from app.domain.section_category import SectionCategory


class RfpSectionResponse(BaseModel):
    """Heading, text, category with confidence, and extracted entities. Implements FR-1.3, FR-1.4, FR-1.8."""

    section_id: uuid.UUID
    position: int
    heading: str
    text: str
    category: SectionCategory
    confidence: float | None
    entities: list[ExtractedEntityResponse]

    @classmethod
    def of(cls, section: RFPSection, entities: list[ExtractedEntityResponse]) -> "RfpSectionResponse":
        """Build the response from a section and its entities."""
        return cls(
            section_id=section.section_id,
            position=section.position,
            heading=section.heading,
            text=section.text,
            category=section.category,
            confidence=section.confidence,
            entities=entities,
        )
