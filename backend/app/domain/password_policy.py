"""Password rule of SEC-7."""

import re
from typing import Final

from app.core.errors import ValidationFailedError

_HAS_LETTER: Final = re.compile(r"[A-Za-z]")
_HAS_DIGIT: Final = re.compile(r"\d")


class PasswordPolicy:
    """Checks that a password is long enough and has letters and digits. Implements SEC-7."""

    def __init__(self, min_length: int) -> None:
        """Keep the configured minimum length."""
        self._min_length = min_length

    def check(self, password: str) -> None:
        """Raise ValidationFailedError when `password` breaks the policy."""
        if len(password) < self._min_length or not _HAS_LETTER.search(password) or not _HAS_DIGIT.search(password):
            raise ValidationFailedError(
                f"Password must be at least {self._min_length} characters and contain letters and digits."
            )
