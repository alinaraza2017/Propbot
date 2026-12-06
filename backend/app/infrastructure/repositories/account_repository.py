"""Platform-wide account lookups used before a user is known (sign-in, links)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.user import User


class AccountRepository:
    """Finds users by email or ID across organisations.

    This is the only unscoped user access: sign-in, activation and reset links
    happen before the organisation is known. It never returns lists.
    Implements FR-13.2, FR-13.4, FR-13.6.
    """

    def __init__(self, session: Session) -> None:
        """Bind the repository to a session."""
        self._session = session

    def find_by_email(self, email: str) -> User | None:
        """Return the user with `email` (case-insensitive), or None."""
        return self._session.scalars(select(User).where(func.lower(User.email) == email.strip().lower())).first()

    def find_by_id(self, user_id: uuid.UUID) -> User | None:
        """Return the user with `user_id`, or None."""
        return self._session.get(User, user_id)

    def add(self, user: User) -> User:
        """Stage a new user (Super Admin creation and first Org Admin)."""
        self._session.add(user)
        return user
