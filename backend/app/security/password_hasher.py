"""Salted password hashing with bcrypt (SEC-7)."""

import bcrypt


class PasswordHasher:
    """Hashes and verifies passwords with bcrypt; plain text is never stored. Implements SEC-7."""

    def __init__(self, rounds: int) -> None:
        """Keep the bcrypt cost factor from the settings."""
        self._rounds = rounds

    def hash(self, password: str) -> str:
        """Return the salted bcrypt hash of `password`."""
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt(self._rounds)).decode()

    def verify(self, password: str, password_hash: str | None) -> bool:
        """True when `password` matches `password_hash`; False for accounts without a password."""
        if password_hash is None:
            return False
        return bcrypt.checkpw(password.encode(), password_hash.encode())
