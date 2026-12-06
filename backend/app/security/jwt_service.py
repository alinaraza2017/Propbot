"""HS256 JSON Web Tokens for sessions, invitations and password resets."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt

from app.core.clock import Clock
from app.core.errors import AuthenticationError
from app.domain.user import User
from app.security.token_claims import TokenClaims
from app.security.token_type import TokenType

_FINGERPRINT_LENGTH = 16


class JwtService:
    """Issues and verifies signed, time-limited tokens.

    Access tokens last 24 h and carry the token version (FR-13.4); invitation
    tokens last 48 h (FR-13.2); reset tokens last 1 h and carry a fingerprint
    of the current password hash, so a link works only once (FR-13.6, SEC-4).
    """

    def __init__(self, secret: str, algorithm: str, lifetimes: dict[TokenType, timedelta], clock: Clock) -> None:
        """Keep the signing key, the algorithm and the lifetime of each token type."""
        self._secret = secret
        self._algorithm = algorithm
        self._lifetimes = lifetimes
        self._clock = clock

    def issue(self, user: User, token_type: TokenType) -> tuple[str, datetime]:
        """Return a signed token of `token_type` for `user` and its expiry time."""
        expires_at = self._clock.now() + self._lifetimes[token_type]
        claims = {
            "sub": str(user.user_id),
            "typ": token_type.value,
            "ver": user.token_version,
            "exp": int(expires_at.timestamp()),
        }
        if token_type is TokenType.RESET:
            claims["pwf"] = self.password_fingerprint(user.password_hash)
        return jwt.encode(claims, self._secret, algorithm=self._algorithm), expires_at

    def verify(self, token: str, expected_type: TokenType) -> TokenClaims:
        """Return the claims of a valid, unexpired token of `expected_type`; raise AuthenticationError otherwise."""
        try:
            claims = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            token_type = TokenType(claims["typ"])
            user_id = uuid.UUID(claims["sub"])
        except (JWTError, KeyError, ValueError) as error:
            raise AuthenticationError("The link or session is invalid or has expired.") from error
        if token_type is not expected_type:
            raise AuthenticationError("The link or session is invalid or has expired.")
        return TokenClaims(
            user_id,
            token_type,
            int(claims.get("ver", -1)),
            claims.get("pwf"),
            datetime.fromtimestamp(claims["exp"], UTC),
        )

    @staticmethod
    def password_fingerprint(password_hash: str | None) -> str:
        """Short digest of the password hash; changes whenever the password changes."""
        return hashlib.sha256((password_hash or "").encode()).hexdigest()[:_FINGERPRINT_LENGTH]
