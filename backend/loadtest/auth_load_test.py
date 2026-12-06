"""Concurrent sign-in and token-validation requests against a running PropBot API (PER-4)."""

import asyncio
import time
from dataclasses import dataclass

import httpx

from loadtest.latency_report import LatencyReport, LatencySample
from loadtest.load_test_accounts import LoadTestCredential

LOGIN_ENDPOINT = "POST /auth/login"
TOKEN_ENDPOINT = "GET /auth/me"


@dataclass(frozen=True)
class LoadTestOptions:
    """How the load is applied."""

    base_url: str
    validation_rounds: int
    login_batch_size: int
    login_batch_pause_seconds: float
    is_tls_verified: bool


class AuthLoadTest:
    """Signs in every user concurrently, then has all of them validate their token at the same time.

    Sign-ins are sent in batches no larger than the per-IP sign-in limit
    (SEC-8), because a load generator uses one IP address; each batch is
    concurrent. Every user then calls GET /auth/me `validation_rounds` times,
    all users at once, which exercises the token, token_version and is_active
    checks of every protected request (FR-13.4, FR-13.5). Verifies PER-4.
    """

    def __init__(self, options: LoadTestOptions, report: LatencyReport) -> None:
        """Keep the options and the report the measurements go to."""
        self._options = options
        self._report = report

    async def run(self, credentials: list[LoadTestCredential]) -> None:
        """Run the sign-in phase and then the token-validation phase."""
        async with httpx.AsyncClient(
            base_url=self._options.base_url, verify=self._options.is_tls_verified, timeout=30.0
        ) as client:
            tokens = await self._sign_in_all(client, credentials)
            for _ in range(self._options.validation_rounds):
                await asyncio.gather(*(self._validate(client, token) for token in tokens))

    async def _sign_in_all(self, client: httpx.AsyncClient, credentials: list[LoadTestCredential]) -> list[str]:
        tokens: list[str] = []
        size = self._options.login_batch_size
        for start in range(0, len(credentials), size):
            if start:
                await asyncio.sleep(self._options.login_batch_pause_seconds)
            batch = credentials[start : start + size]
            tokens += [
                token for token in await asyncio.gather(*(self._sign_in(client, item) for item in batch)) if token
            ]
        return tokens

    async def _sign_in(self, client: httpx.AsyncClient, credential: LoadTestCredential) -> str | None:
        body = {"email": credential.email, "password": credential.password}
        response = await self._timed(LOGIN_ENDPOINT, client.post("/auth/login", json=body))
        return response.json()["access_token"] if response.status_code == 200 else None

    async def _validate(self, client: httpx.AsyncClient, token: str) -> None:
        await self._timed(TOKEN_ENDPOINT, client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}))

    async def _timed(self, endpoint: str, request) -> httpx.Response:
        started = time.perf_counter()
        response = await request
        self._report.add(LatencySample(endpoint, (time.perf_counter() - started) * 1000, response.status_code))
        return response
