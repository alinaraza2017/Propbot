"""Temporary signed-in users of one organisation for the PER-4 load test."""

import secrets
import uuid
from dataclasses import dataclass

from app.domain.role import Role
from app.domain.user import User
from app.infrastructure.database import Database
from app.security.password_hasher import PasswordHasher


@dataclass(frozen=True)
class LoadTestCredential:
    """Email and password of one temporary load-test user."""

    email: str
    password: str


class LoadTestAccounts:
    """Creates active Presales Engineers in one organisation and deactivates them afterwards.

    The accounts get random passwords that exist only in memory. Deactivation
    is final (FR-13.5), so the accounts can never be used after the test.
    Supports the PER-4 verification.
    """

    def __init__(self, database: Database, hasher: PasswordHasher) -> None:
        """Keep the database and the password hasher of the application."""
        self._database = database
        self._hasher = hasher

    def create(self, org_id: uuid.UUID, count: int) -> list[LoadTestCredential]:
        """Create `count` active users in `org_id` and return their credentials."""
        run_id = secrets.token_hex(3)
        credentials = [
            LoadTestCredential(f"loadtest-{run_id}-{number:02d}@loadtest.example.com", secrets.token_urlsafe(12) + "7a")
            for number in range(1, count + 1)
        ]
        with self._database.session() as session:
            for credential in credentials:
                user = User.invite(credential.email, "Load test user", Role.PRESALES_ENGINEER, org_id)
                user.activate(self._hasher.hash(credential.password))
                session.add(user)
            session.commit()
        return credentials

    def deactivate(self, credentials: list[LoadTestCredential]) -> None:
        """Deactivate every load-test account so its tokens stop working."""
        emails = {credential.email for credential in credentials}
        with self._database.session() as session:
            for user in session.query(User).filter(User.email.in_(emails)):
                user.deactivate()
            session.commit()
