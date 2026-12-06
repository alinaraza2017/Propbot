"""Email delivery of invitation and reset links (CI-2)."""

import smtplib
from email.message import EmailMessage

from app.core.errors import EmailDeliveryError
from app.core.settings import Settings


class NotificationService:
    """Sends minimal emails that carry a signed, time-limited link (Figure 3.26).

    Phase 1 uses only the email channel. Implements FR-13.2, FR-13.6, CI-2.
    """

    def __init__(self, settings: Settings) -> None:
        """Keep the SMTP settings."""
        self._settings = settings

    def email(self, address: str, subject: str, body: str) -> None:
        """Send a plain-text email to `address`."""
        message = EmailMessage()
        message["From"] = self._settings.mail_sender
        message["To"] = address
        message["Subject"] = subject
        message.set_content(body)
        try:
            with smtplib.SMTP(self._settings.smtp_host, self._settings.smtp_port, timeout=15) as smtp:
                if self._settings.smtp_use_tls:
                    smtp.starttls()
                if self._settings.smtp_username:
                    smtp.login(self._settings.smtp_username, self._settings.smtp_password.get_secret_value())
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            raise EmailDeliveryError("The email could not be sent. Please try again later.") from error
