"""Application error types translated to HTTP responses by the API layer."""


class PropBotError(Exception):
    """Base class of all expected application errors.

    Each subclass carries the HTTP status the API layer returns, so business
    rules never depend on FastAPI (Section 3.2.1).
    """

    status_code: int = 400

    def __init__(self, detail: str) -> None:
        """Store the user-visible message."""
        super().__init__(detail)
        self.detail = detail


class ValidationFailedError(PropBotError):
    """Input breaks a business rule (422)."""

    status_code = 422


class AuthenticationError(PropBotError):
    """Credentials or token are missing, invalid or expired (401). Implements SEC-2."""

    status_code = 401


class AccountLockedError(PropBotError):
    """The account is locked after repeated failures (423). Implements SEC-7."""

    status_code = 423


class PermissionDeniedError(PropBotError):
    """The role may not perform the action (403, no data). Implements SEC-1."""

    status_code = 403


class NotFoundError(PropBotError):
    """The resource does not exist inside the caller's organisation (404). Implements SEC-3."""

    status_code = 404


class ConflictError(PropBotError):
    """The request conflicts with the current state (409)."""

    status_code = 409


class FileRejectedError(PropBotError):
    """An uploaded file failed type, size or malware checks (422). Implements SEC-9."""

    status_code = 422


class RateLimitedError(PropBotError):
    """Too many requests in the current window (429). Implements SEC-8."""

    status_code = 429


class AiServiceUnavailableError(PropBotError):
    """The OpenAI API failed or timed out; the user may retry (503). Implements REL-5."""

    status_code = 503


class TokenBudgetExceededError(PropBotError):
    """The organisation used its monthly AI token budget (429). Implements OPS-3."""

    status_code = 429


class EmailDeliveryError(PropBotError):
    """The SMTP server did not accept an invitation or reset email (503). Implements CI-2."""

    status_code = 503


class StorageUnavailableError(PropBotError):
    """ChromaDB could not be reached (503). Implements FR-12.2."""

    status_code = 503
