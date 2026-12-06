"""A requirement in the registry (W-09)."""

import uuid

from pydantic import BaseModel

from app.domain.requirement import Requirement
from app.domain.requirement_kind import RequirementKind
from app.domain.requirement_status import RequirementStatus
from app.domain.section_category import SectionCategory


class RequirementResponse(BaseModel):
    """ID, text, rating kind, registry status, source category and merge target. Implements FR-1.10."""

    requirement_id: uuid.UUID
    req_code: str
    text: str
    kind: RequirementKind
    status: RequirementStatus
    category: SectionCategory | None
    merged_into: str | None

    @classmethod
    def list_of(cls, rows: list[tuple[Requirement, SectionCategory | None]]) -> list["RequirementResponse"]:
        """Build the registry, naming the requirement each merged one was merged into."""
        code_of = {requirement.requirement_id: requirement.req_code for requirement, _ in rows}
        return [
            cls(
                requirement_id=requirement.requirement_id,
                req_code=requirement.req_code,
                text=requirement.text,
                kind=RequirementKind(requirement.kind),
                status=requirement.status,
                category=category,
                merged_into=code_of.get(requirement.duplicate_of) if requirement.duplicate_of else None,
            )
            for requirement, category in rows
        ]
