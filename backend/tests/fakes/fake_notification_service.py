"""Test double of NotificationService."""

import re
from dataclasses import dataclass

_TOKEN = re.compile(r"token=([A-Za-z0-9_\-.]+)")


@dataclass(frozen=True)
class SentEmail:
    """One captured email."""

    address: str
    subject: str
    body: str

    @property
    def token(self) -> str:
        """The signed token carried by the email's link."""
        match = _TOKEN.search(self.body)
        assert match is not None
        return match.group(1)


class FakeNotificationService:
    """Captures emails instead of sending them over SMTP."""

    def __init__(self) -> None:
        """Start with an empty outbox."""
        self.outbox: list[SentEmail] = []

    def email(self, address: str, subject: str, body: str) -> None:
        """Record the email."""
        self.outbox.append(SentEmail(address, subject, body))

    def last_to(self, address: str) -> SentEmail:
        """The newest email sent to `address`."""
        return [sent for sent in self.outbox if sent.address == address][-1]
