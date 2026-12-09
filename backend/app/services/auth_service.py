"""Sign-in, token validation, activation and password reset (Module 13, Figure 3.47)."""

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.errors import AccountLockedError, AuthenticationError
from app.core.settings import Settings
from app.domain.audit_action import AuditAction
from app.domain.password_policy import PasswordPolicy
from app.domain.role import Role
from app.domain.user import User
from app.infrastructure.notification_service import NotificationService
from app.infrastructure.repositories.account_repository import AccountRepository
from app.infrastructure.repositories.organisation_repository import OrganisationRepository
from app.security.jwt_service import JwtService
from app.security.password_hasher import PasswordHasher
from app.security.token_type import TokenType
from app.services.audit_service import AuditService
from app.services.session_grant import SessionGrant

_INVALID_CREDENTIALS = "Invalid email or password."


class AuthService:
    """Authenticates users and handles the account transitions of Figure 3.47.

    Implements FR-13.2 (activation), FR-13.4, FR-13.5 (token version check),
    FR-13.6, SEC-2, SEC-4, SEC-7.
    """

    def __init__(
        self,
        session: Session,
        hasher: PasswordHasher,
        jwt_service: JwtService,
        notifications: NotificationService,
        settings: Settings,
        clock: Clock,
    ) -> None:
        """Wire the collaborators of the authentication use cases."""
        self._session = session
        self._accounts = AccountRepository(session)
        self._hasher = hasher
        self._jwt_service = jwt_service
        self._notifications = notifications
        self._settings = settings
        self._clock = clock
        self._audit = AuditService(session)
        self._password_policy = PasswordPolicy(settings.password_min_length)

    def login(self, email: str, password: str) -> SessionGrant:
        """Check the credentials, apply the lockout rule and issue a 24-hour token. Implements FR-13.4, SEC-7."""
        user = self._accounts.find_by_email(email)
        now = self._clock.now()
        if user is None or user.password_hash is None:
            raise AuthenticationError(_INVALID_CREDENTIALS)
        if user.is_locked(now):
            minutes = max(1, int((user.locked_until - now).total_seconds() // 60) + 1)
            raise AccountLockedError(
                f"The account is locked after repeated failed sign-ins. Try again in {minutes} min."
            )
        if not self._hasher.verify(password, user.password_hash):
            self._register_failure(user)
            raise AuthenticationError(_INVALID_CREDENTIALS)
        if not user.is_active:
            raise AuthenticationError("This account has been deactivated.")
        user.register_successful_login()
        self._audit.record(user, AuditAction.USER_LOGIN, {"email": user.email})
        self._session.commit()
        token, expires_at = self._jwt_service.issue(user, TokenType.ACCESS)
        return SessionGrant(token, expires_at, user)

    def authenticate(self, token: str) -> User:
        """Return the user of a valid access token; reject inactive users and outdated token versions.

        Implements FR-13.4, FR-13.5, SEC-2.
        """
        claims = self._jwt_service.verify(token, TokenType.ACCESS)
        user = self._accounts.find_by_id(claims.user_id)
        if user is None or not user.accepts_token_version(claims.token_version):
            raise AuthenticationError("Your session has ended. Please sign in again.")
        return user

    def invitation(self, token: str) -> tuple[User, str]:
        """Return the pending user of a valid invitation link and its organisation name (W-04). Implements FR-13.2."""
        user = self._pending_user(token)
        organisation = OrganisationRepository(self._session).get(user.org_id).name if user.org_id else "PropBot"
        return user, organisation

    def activate(self, token: str, password: str) -> User:
        """Set the first password when the 48-hour link is valid and the password meets SEC-7. Implements FR-13.2."""
        user = self._pending_user(token)
        self._password_policy.check(password)
        user.activate(self._hasher.hash(password))
        self._audit.record(user, AuditAction.USER_ACTIVATION, {"email": user.email})
        self._session.commit()
        return user

    def request_password_reset(self, email: str) -> None:
        """Email a signed 1-hour reset link to an active account; silent for unknown addresses. Implements FR-13.6."""
        user = self._accounts.find_by_email(email)
        if user is None or not user.is_active:
            return
        token, _ = self._jwt_service.issue(user, TokenType.RESET)
        link = f"{self._settings.public_base_url.rstrip('/')}/reset-password?token={token}"
        body = (
            f"Hello {user.name},\n\nUse this link within {self._settings.reset_token_minutes} minutes to set a "
            f"new PropBot password:\n\n{link}\n\nIf you did not ask for this, ignore this email.\n"
        )
        self._notifications.email(user.email, "Reset your PropBot password", body)

    def reset_password(self, token: str, password: str) -> None:
        """Set a new password from a valid, unused reset link. Implements FR-13.6, SEC-4."""
        claims = self._jwt_service.verify(token, TokenType.RESET)
        user = self._accounts.find_by_id(claims.user_id)
        is_unused = user is not None and claims.password_fingerprint == JwtService.password_fingerprint(
            user.password_hash
        )
        if not is_unused or not user.accepts_token_version(claims.token_version):
            raise AuthenticationError("The reset link is invalid, already used or expired.")
        self._password_policy.check(password)
        user.reset_password(self._hasher.hash(password))
        self._audit.record(user, AuditAction.PASSWORD_RESET, {"email": user.email})
        self._session.commit()

    def create_super_admin(self, email: str, name: str, password: str) -> User:
        """Create the platform's Super Admin from the command line (D15). Implements FR-13.1."""
        if self._accounts.find_by_email(email) is not None:
            raise AuthenticationError("A user with this email already exists.")
        self._password_policy.check(password)
        user = User.invite(email, name, Role.SUPER_ADMIN, None)
        user.activate(self._hasher.hash(password))
        self._accounts.add(user)
        self._session.commit()
        return user

    def _pending_user(self, token: str) -> User:
        claims = self._jwt_service.verify(token, TokenType.INVITATION)
        user = self._accounts.find_by_id(claims.user_id)
        if user is None or not user.is_pending or claims.token_version != user.token_version:
            raise AuthenticationError("This invitation link is invalid, already used or expired.")
        return user

    def _register_failure(self, user: User) -> None:
        settings = self._settings
        locked_now = user.register_failed_login(
            self._clock.now(),
            timedelta(minutes=settings.lockout_window_minutes),
            settings.lockout_max_failures,
            timedelta(minutes=settings.lockout_duration_minutes),
        )
        if locked_now:
            self._audit.record(
                user, AuditAction.ACCOUNT_LOCKED, {"email": user.email, "locked_until": user.locked_until.isoformat()}
            )
        self._session.commit()
