"""A possible bid closing date found in the RFP (FR-1.9)."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ClosingDateCandidate:
    """The parsed date and time and the text it was read from. Implements FR-1.9."""

    value: datetime
    source: str

    def to_record(self) -> dict[str, str]:
        """JSON form stored on the RFP document."""
        return {"value": self.value.isoformat(), "source": self.source}
