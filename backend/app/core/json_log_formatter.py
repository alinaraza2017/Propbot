"""JSON log formatting (OPS-1)."""

import json
import logging
from datetime import UTC, datetime
from typing import Final

from app.core.request_context import RequestContext

_EXTRA_FIELDS: Final = ("duration_ms", "method", "path", "status_code", "event")


class JsonLogFormatter(logging.Formatter):
    """Formats every log record as one JSON object with request and user IDs.

    Only fields listed in `_EXTRA_FIELDS` are copied from `extra`, so request
    bodies, passwords, tokens and RFP text never reach the log. Implements OPS-1.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Return the JSON line of one record."""
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": RequestContext.request_id(),
            "user_id": RequestContext.user_id(),
        }
        for field in _EXTRA_FIELDS:
            if hasattr(record, field):
                entry[field] = getattr(record, field)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)
