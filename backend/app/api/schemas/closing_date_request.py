"""Body of the closing-date confirmation (W-08)."""

from datetime import datetime

from pydantic import BaseModel


class ClosingDateRequest(BaseModel):
    """Bid closing date and time; without a time zone it is read as local tender time. Implements FR-1.9."""

    closing_date: datetime
