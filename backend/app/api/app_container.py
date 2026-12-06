"""Composition root: builds the long-lived collaborators once per application."""

from datetime import timedelta

import openai

from app.ai.embedding_client import EmbeddingClient
from app.ai.llm_client import LLMClient
from app.core.clock import Clock
from app.core.settings import Settings
from app.infrastructure.database import Database
from app.infrastructure.file_vault import FileVault
from app.infrastructure.malware_scanner import MalwareScanner
from app.infrastructure.notification_service import NotificationService
from app.infrastructure.vector_store import VectorStore
from app.security.access_policy import AccessPolicy
from app.security.file_signature import FileSignature
from app.security.jwt_service import JwtService
from app.security.password_hasher import PasswordHasher
from app.security.rate_limiter import RateLimiter
from app.security.token_type import TokenType
from app.security.upload_validator import UploadValidator

_UNCONFIGURED_KEY = "not-configured"
_MIN_JWT_SECRET_LENGTH = 32


class AppContainer:
    """Creates and holds the long-lived infrastructure, security and AI adapters.

    Application services are cheap and request-scoped, so FastAPI dependencies
    build them per request from these adapters (tests replace adapters with fakes).

    Collaborators are passed through constructors (CLAUDE.md section 3); this
    object is created by `create_app` and stored on `app.state`, not as a global.
    """

    def __init__(self, settings: Settings) -> None:
        """Build the adapters from the settings; refuse a weak JWT signing key (SEC-6)."""
        secret = settings.jwt_secret.get_secret_value()
        if len(secret) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError("PROPBOT_JWT_SECRET must be set to at least 32 random characters.")
        self.settings = settings
        self.clock = Clock()
        self.database = Database(settings.database_url)
        self.vector_store = VectorStore(settings.chroma_host, settings.chroma_port)
        self.file_vault = FileVault(settings.vault_root)
        self.notifications = NotificationService(settings)
        self.malware_scanner = MalwareScanner(
            settings.clamav_host, settings.clamav_port, settings.clamav_timeout_seconds
        )
        self.upload_validator = UploadValidator(settings.max_upload_mb, self.malware_scanner, FileSignature())
        self.password_hasher = PasswordHasher(settings.bcrypt_rounds)
        self.jwt_service = JwtService(secret, settings.jwt_algorithm, self._token_lifetimes(settings), self.clock)
        self.access_policy = AccessPolicy()
        self.auth_rate_limiter = RateLimiter(settings.auth_rate_limit_per_minute)
        openai_client = openai.OpenAI(
            api_key=settings.openai_api_key.get_secret_value() or _UNCONFIGURED_KEY,
            timeout=settings.openai_timeout_seconds,
            max_retries=settings.openai_max_retries,
        )
        self.llm_client = LLMClient(openai_client, settings.llm_model)
        self.embedding_client = EmbeddingClient(openai_client, settings.embedding_model)

    @staticmethod
    def _token_lifetimes(settings: Settings) -> dict[TokenType, timedelta]:
        return {
            TokenType.ACCESS: timedelta(hours=settings.access_token_hours),
            TokenType.INVITATION: timedelta(hours=settings.invitation_token_hours),
            TokenType.RESET: timedelta(minutes=settings.reset_token_minutes),
        }
