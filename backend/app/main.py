"""FastAPI application factory."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.app_container import AppContainer
from app.api.request_logging_middleware import RequestLoggingMiddleware
from app.api.routers import (
    audit_log_router,
    auth_router,
    health_router,
    organisation_router,
    project_router,
    user_router,
    vault_router,
)
from app.core.errors import PropBotError
from app.core.logging_setup import LoggingSetup
from app.core.settings import Settings, get_settings


def create_app(settings: Settings | None = None, container: AppContainer | None = None) -> FastAPI:
    """Build the API with its middleware, error handling and routers."""
    settings = settings or get_settings()
    LoggingSetup(settings).configure()
    app = FastAPI(title="PropBot API", version="0.1.0")
    app.state.container = container or AppContainer(settings)
    app.add_middleware(RequestLoggingMiddleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["Content-Disposition"],
        )

    @app.exception_handler(PropBotError)
    async def handle_propbot_error(_: Request, error: PropBotError) -> JSONResponse:
        return JSONResponse({"detail": error.detail}, status_code=error.status_code)

    for router in (
        health_router,
        auth_router,
        organisation_router,
        user_router,
        audit_log_router,
        project_router,
        vault_router,
    ):
        app.include_router(router.router)
    return app
