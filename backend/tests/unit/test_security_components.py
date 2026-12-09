"""Password policy, JWT service, rate limiter and upload validator (SEC-4, SEC-7, SEC-8, SEC-9)."""

import io
import uuid
import zipfile
from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import AuthenticationError, FileRejectedError, RateLimitedError, ValidationFailedError
from app.domain.password_policy import PasswordPolicy
from app.domain.role import Role
from app.domain.user import User
from app.security.file_kind import FileKind
from app.security.file_signature import FileSignature
from app.security.jwt_service import JwtService
from app.security.rate_limiter import RateLimiter
from app.security.token_type import TokenType
from app.security.upload_validator import UploadValidator
from tests.fakes.fake_malware_scanner import EICAR_MARKER, FakeMalwareScanner

SECRET = "unit-test-secret-unit-test-secret-012345"
LIFETIMES = {
    TokenType.ACCESS: timedelta(hours=24),
    TokenType.INVITATION: timedelta(hours=48),
    TokenType.RESET: timedelta(hours=1),
}


class _FixedClock:
    def __init__(self, now: datetime) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current


def _user() -> User:
    user = User.invite("u@example.com", "U", Role.REVIEWER, uuid.uuid4())
    user.activate("hash")
    return user


def _docx_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<w:document/>")
    return buffer.getvalue()


@pytest.mark.parametrize("password", ["short1", "lettersonlyhere", "1234567890"])
def test_weak_passwords_are_refused_sec_7(password):
    """SEC-7: passwords need at least 10 characters with letters and digits."""
    with pytest.raises(ValidationFailedError):
        PasswordPolicy(10).check(password)


def test_strong_password_is_accepted_sec_7():
    """SEC-7: a compliant password passes."""
    PasswordPolicy(10).check("Password123")


def test_access_token_expires_after_24_hours_fr_13_4():
    """FR-13.4: the access token is valid within 24 hours and rejected after."""
    clock = _FixedClock(datetime.now(UTC))
    service = JwtService(SECRET, "HS256", LIFETIMES, clock)
    token, expires_at = service.issue(_user(), TokenType.ACCESS)
    assert expires_at - clock.current == timedelta(hours=24)
    assert service.verify(token, TokenType.ACCESS).token_version == 0
    clock.current = clock.current - timedelta(hours=25)
    expired, _ = service.issue(_user(), TokenType.ACCESS)
    with pytest.raises(AuthenticationError):
        service.verify(expired, TokenType.ACCESS)


def test_invitation_link_lasts_48_hours_fr_13_2():
    """FR-13.2: the invitation token expires 48 hours after it is issued."""
    clock = _FixedClock(datetime.now(UTC))
    _, expires_at = JwtService(SECRET, "HS256", LIFETIMES, clock).issue(_user(), TokenType.INVITATION)
    assert expires_at - clock.current == timedelta(hours=48)


def test_token_of_another_type_is_refused_sec_4():
    """SEC-4: an invitation or reset token cannot be used as a session token."""
    service = JwtService(SECRET, "HS256", LIFETIMES, _FixedClock(datetime.now(UTC)))
    token, _ = service.issue(_user(), TokenType.RESET)
    with pytest.raises(AuthenticationError):
        service.verify(token, TokenType.ACCESS)


def test_rate_limiter_refuses_requests_over_the_limit_sec_8():
    """SEC-8: the 11th request within a minute is refused; the window then slides."""
    now = [0.0]
    limiter = RateLimiter(10, 60.0, clock=lambda: now[0])
    for _ in range(10):
        limiter.hit("10.0.0.1")
    with pytest.raises(RateLimitedError):
        limiter.hit("10.0.0.1")
    limiter.hit("10.0.0.2")
    now[0] = 61.0
    limiter.hit("10.0.0.1")


def test_upload_validator_checks_signature_size_and_malware_sec_9():
    """SEC-9: content must match the extension, stay within the size limit and pass the scan."""
    validator = UploadValidator(1, FakeMalwareScanner(), FileSignature())
    allowed = frozenset({FileKind.PDF, FileKind.DOCX})
    accepted = validator.validate("../../etc/RFP 2026.pdf", b"%PDF-1.7 content", allowed)
    assert accepted.kind is FileKind.PDF and accepted.file_name == "RFP 2026.pdf"
    assert validator.validate("tender.docx", _docx_bytes(), allowed).kind is FileKind.DOCX
    rejected = [
        ("renamed.pdf", b"MZ\x90\x00 executable"),
        ("mismatch.docx", b"%PDF-1.7"),
        ("large.pdf", b"%PDF-" + b"0" * (1024 * 1024)),
        ("infected.pdf", b"%PDF-1.7 " + EICAR_MARKER),
        ("empty.pdf", b""),
    ]
    for file_name, content in rejected:
        with pytest.raises(FileRejectedError):
            validator.validate(file_name, content, allowed)
