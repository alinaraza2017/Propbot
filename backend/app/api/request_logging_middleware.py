"""Per-request structured logging (OPS-1)."""

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.request_context import RequestContext

_LOGGER = logging.getLogger("propbot.request")
REQUEST_ID_HEADER = "X-Request-ID"


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Assigns a request ID and logs method, path, status and duration of every request.

    Bodies and headers are never logged, so no password, token or RFP text
    reaches the log. Implements OPS-1.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Serve the request and write one JSON log line about it."""
        RequestContext.set_request_id(request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex)
        RequestContext.set_user_id("-")
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        response.headers[REQUEST_ID_HEADER] = RequestContext.request_id()
        # The endpoint runs in a child task, so its user ID comes back through request.state.
        RequestContext.set_user_id(getattr(request.state, "user_id", "-"))
        _LOGGER.info(
            "request served",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
