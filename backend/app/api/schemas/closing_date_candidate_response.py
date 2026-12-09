"""A detected closing date shown for confirmation (W-08)."""

from datetime import datetime

from pydantic import BaseModel


class ClosingDateCandidateResponse(BaseModel):
    """Parsed date and time and the RFP text it was read from. Implements FR-1.9."""

    value: datetime
    source: str
