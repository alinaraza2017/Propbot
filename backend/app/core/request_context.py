"""Per-request values that structured logs carry (OPS-1)."""

from contextvars import ContextVar
from typing import Final

_REQUEST_ID: Final[ContextVar[str]] = ContextVar("request_id", default="-")
_USER_ID: Final[ContextVar[str]] = ContextVar("user_id", default="-")


class RequestContext:
    """Holds the request ID and user ID of the request being served.

    Context variables keep the values separate per request even when requests
    run concurrently. Implements OPS-1.
    """

    @staticmethod
    def set_request_id(request_id: str) -> None:
        """Remember the ID of the current request."""
        _REQUEST_ID.set(request_id)

    @staticmethod
    def set_user_id(user_id: str) -> None:
        """Remember the authenticated user of the current request."""
        _USER_ID.set(user_id)

    @staticmethod
    def request_id() -> str:
        """Return the current request ID, or '-' outside a request."""
        return _REQUEST_ID.get()

    @staticmethod
    def user_id() -> str:
        """Return the current user ID, or '-' when not signed in."""
        return _USER_ID.get()
