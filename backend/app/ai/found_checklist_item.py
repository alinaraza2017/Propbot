"""A checklist item ready to be stored (FR-2.1-FR-2.3)."""

from dataclasses import dataclass

from app.domain.team import Team


@dataclass(frozen=True)
class FoundChecklistItem:
    """Document name, mandatory flag, team and the RFP sentence it came from. Implements FR-2.1-FR-2.3."""

    document_name: str
    is_mandatory: bool
    team: Team
    source_sentence: str
