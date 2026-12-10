"""FastAPI application factory."""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.app_container import AppContainer
from app.api.dependencies import get_rfp_parsing_service
from app.api.request_logging_middleware import RequestLoggingMiddleware
from app.api.routers import (
    audit_log_router,
    auth_router,
    checklist_router,
    compliance_router,
    health_router,
    notification_router,
    organisation_router,
    project_router,
    requirement_router,
    rfp_router,
    task_router,
    user_router,
    vault_router,
)
from app.core.errors import PropBotError
from app.core.logging_setup import LoggingSetup
from app.core.settings import Settings, get_settings
from app.infrastructure.daily_job_runner import DailyJobRunner


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Background parses do not survive a restart; mark them failed so they can be retried (REL-6).
    container = app.state.container
    get_rfp_parsing_service(container).recover_interrupted()
    # The daily overdue and deadline check runs inside the API process (FR-17.4, decision I87).
    runner = DailyJobRunner(container.task_deadline_check.run, container.settings.task_check_interval_hours * 3600)
    check = asyncio.create_task(runner.run_forever())
    yield
    check.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await check


def create_app(settings: Settings | None = None, container: AppContainer | None = None) -> FastAPI:
    """Build the API with its middleware, error handling and routers."""
    settings = settings or get_settings()
    LoggingSetup(settings).configure()
    app = FastAPI(title="PropBot API", version="0.1.0", lifespan=_lifespan)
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
        rfp_router,
        project_router,
        requirement_router,
        checklist_router,
        compliance_router,
        vault_router,
        task_router,
        notification_router,
    ):
        app.include_router(router.router)
    return app
