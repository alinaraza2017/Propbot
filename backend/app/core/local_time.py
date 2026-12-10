"""Reads dates typed by engineers in the tender's local time zone."""

from datetime import datetime
from zoneinfo import ZoneInfo


class LocalTime:
    """Attaches the configured local time zone to dates entered without one (e.g. PKT on W-08, W-45)."""

    def __init__(self, local_timezone: str) -> None:
        """Keep the configured time zone (OPS-5)."""
        self._zone = ZoneInfo(local_timezone)

    def aware(self, moment: datetime) -> datetime:
        """`moment` unchanged when it has a time zone, otherwise read as local time."""
        return moment if moment.tzinfo is not None else moment.replace(tzinfo=self._zone)
