"""Credentials of one temporary load-test user (PER-4)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LoadTestCredential:
    """Email and password of one temporary load-test user."""

    email: str
    password: str
