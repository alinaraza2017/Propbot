"""Platform-level clean-up of parses interrupted by a restart (REL-6)."""

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.domain.parse_status import ParseStatus
from app.domain.rfp_document import RFPDocument


class ParseRecoveryRepository:
    """Marks documents that were still being parsed when the API stopped as failed.

    It runs once at start-up for all organisations, outside any user request,
    so it is not organisation-scoped (like OrganisationRepository). Implements REL-6.
    """

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session."""
        self._session = session

    def fail_interrupted(self, reason: str) -> int:
        """Set every Parsing or Classified document to Failed with `reason`; return how many changed."""
        result = self._session.execute(
            update(RFPDocument)
            .where(RFPDocument.parse_status.in_([ParseStatus.PARSING, ParseStatus.CLASSIFIED]))
            .values(parse_status=ParseStatus.FAILED, parse_error=reason)
        )
        return result.rowcount
