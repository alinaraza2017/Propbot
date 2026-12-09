"""Row of the Super Admin's organisation list (W-34)."""

from dataclasses import dataclass

from app.domain.organisation import Organisation


@dataclass(frozen=True)
class OrganisationSummary:
    """An organisation with its active user count and initial admin. Implements FR-12.3."""

    organisation: Organisation
    active_user_count: int
    initial_admin_email: str | None
