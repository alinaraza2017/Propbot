"""Business rules of the User entity (FR-13.2, FR-13.4, FR-13.5, SEC-7)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import ConflictError
from app.domain.permission import Permission
from app.domain.role import Role
from app.domain.user import User

NOW = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
WINDOW = timedelta(minutes=15)
LOCK = timedelta(minutes=15)


def _active_user(role: Role = Role.PRESALES_ENGINEER) -> User:
    user = User.invite("a@example.com", "A", role, uuid.uuid4())
    user.activate("hash")
    return user


def test_invited_user_is_pending_until_activation_fr_13_2():
    """FR-13.2: an invited user has no password and cannot sign in until activation."""
    user = User.invite("A@Example.com", "A", Role.REVIEWER, uuid.uuid4())
    assert user.is_pending and not user.is_active and user.email == "a@example.com"
    user.activate("hash")
    assert user.is_active and not user.is_pending
    with pytest.raises(ConflictError):
        user.activate("other")


def test_fifth_failure_within_window_locks_account_sec_7():
    """SEC-7: five failures within 15 minutes lock the account for 15 minutes."""
    user = _active_user()
    results = [user.register_failed_login(NOW + timedelta(minutes=minute), WINDOW, 5, LOCK) for minute in range(5)]
    assert results == [False, False, False, False, True]
    assert user.is_locked(NOW + timedelta(minutes=10))
    assert not user.is_locked(NOW + timedelta(minutes=20))


def test_failures_outside_window_start_a_new_count_sec_7():
    """SEC-7: failures spread over more than 15 minutes do not lock the account."""
    user = _active_user()
    for minute in (0, 5, 10, 14):
        user.register_failed_login(NOW + timedelta(minutes=minute), WINDOW, 5, LOCK)
    assert not user.register_failed_login(NOW + timedelta(minutes=16), WINDOW, 5, LOCK)
    assert not user.is_locked(NOW + timedelta(minutes=16))


def test_deactivation_increments_token_version_fr_13_5():
    """FR-13.5: deactivation sets is_active false and invalidates every issued token version."""
    user = _active_user()
    version = user.token_version
    assert user.accepts_token_version(version)
    user.deactivate()
    assert not user.is_active and user.token_version == version + 1
    assert not user.accepts_token_version(version) and not user.accepts_token_version(user.token_version)


def test_roles_grant_only_their_permissions_fr_13_1():
    """FR-13.1: permissions follow the five fixed roles."""
    assert _active_user(Role.SUPER_ADMIN).has_permission(Permission.MANAGE_ORGANISATIONS)
    assert not _active_user(Role.SUPER_ADMIN).has_permission(Permission.VIEW_PROJECTS)
    assert _active_user(Role.ORG_ADMIN).has_permission(Permission.MANAGE_USERS)
    assert not _active_user(Role.REVIEWER).has_permission(Permission.UPLOAD_RFP)
    assert not _active_user(Role.READ_ONLY).has_permission(Permission.MANAGE_COMPLIANCE)
