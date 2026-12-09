"""Creates organisations and users directly in the test database."""

import uuid

from sqlalchemy.orm import Session

from app.domain.organisation import Organisation
from app.domain.role import Role
from app.domain.user import User
from app.security.password_hasher import PasswordHasher

DEFAULT_PASSWORD = "Password123"


class AccountFactory:
    """Builds active accounts with a known password for tests."""

    def __init__(self, session: Session, hasher: PasswordHasher) -> None:
        """Keep the session and the hasher of the test container."""
        self._session = session
        self._hasher = hasher

    def organisation(self, name: str = "Test Org") -> Organisation:
        """Create and commit an organisation."""
        organisation = Organisation(org_id=uuid.uuid4(), name=name)
        self._session.add(organisation)
        self._session.commit()
        return organisation

    def user(self, role: Role, org_id: uuid.UUID | None, email: str | None = None) -> User:
        """Create and commit an active user with DEFAULT_PASSWORD."""
        user = User.invite(email or f"{uuid.uuid4().hex[:8]}@example.com", f"{role.value} user", role, org_id)
        user.activate(self._hasher.hash(DEFAULT_PASSWORD))
        self._session.add(user)
        self._session.commit()
        return user
