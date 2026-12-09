"""Body of the re-label request (W-07)."""

from pydantic import BaseModel

from app.domain.section_category import SectionCategory


class SectionCategoryRequest(BaseModel):
    """The new category of a section. Implements FR-1.8."""

    category: SectionCategory
