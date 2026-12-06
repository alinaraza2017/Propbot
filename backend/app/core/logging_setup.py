"""Configuration of the structured application log (OPS-1)."""

import logging
import sys
from logging.handlers import TimedRotatingFileHandler

from app.core.json_log_formatter import JsonLogFormatter
from app.core.settings import Settings


class LoggingSetup:
    """Sends JSON logs to stdout and to a daily rotated file kept for the retention period.

    The application log is kept apart from the audit log (OPS-1, FR-15.1).
    Implements OPS-1.
    """

    def __init__(self, settings: Settings) -> None:
        """Keep the settings that decide level, directory and retention."""
        self._settings = settings

    def configure(self) -> None:
        """Replace the root handlers with the JSON handlers."""
        formatter = JsonLogFormatter()
        handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
        if self._log_dir_is_writable():
            handlers.append(
                TimedRotatingFileHandler(
                    self._settings.log_dir / "propbot.log",
                    when="midnight",
                    backupCount=self._settings.log_retention_days,
                    encoding="utf-8",
                )
            )
        root = logging.getLogger()
        root.handlers.clear()
        for handler in handlers:
            handler.setFormatter(formatter)
            root.addHandler(handler)
        root.setLevel(self._settings.log_level)

    def _log_dir_is_writable(self) -> bool:
        try:
            self._settings.log_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            # Running outside the container (tests, local tools): stdout only.
            return False
        return True
