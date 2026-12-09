"""Rules that complete the LLM's checklist answer (FR-2.2, FR-2.3, D11)."""

from dataclasses import dataclass

from app.domain.section_category import SectionCategory
from app.domain.team import Team


@dataclass(frozen=True)
class ChecklistRules:
    """Team per section category and the modal verbs meaning mandatory or optional. Implements FR-2.2, FR-2.3."""

    team_by_category: dict[SectionCategory, Team]
    mandatory_modals: tuple[str, ...]
    optional_modals: tuple[str, ...]
