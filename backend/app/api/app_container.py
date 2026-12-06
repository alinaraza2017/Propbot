"""Composition root: builds the long-lived collaborators once per application."""

import openai

from app.ai.embedding_client import EmbeddingClient
from app.ai.llm_client import LLMClient
from app.core.settings import Settings
from app.infrastructure.database import Database
from app.infrastructure.vector_store import VectorStore

_UNCONFIGURED_KEY = "not-configured"
_MIN_JWT_SECRET_LENGTH = 32


class AppContainer:
    """Creates and holds the long-lived infrastructure and AI adapters.

    Application services are cheap and request-scoped, so FastAPI dependencies
    build them per request from these adapters (tests replace adapters with fakes).

    Collaborators are passed through constructors (CLAUDE.md section 3); this
    object is created by `create_app` and stored on `app.state`, not as a global.
    """

    def __init__(self, settings: Settings) -> None:
        """Build the infrastructure objects from the settings; refuse a weak JWT signing key (SEC-6)."""
        if len(settings.jwt_secret.get_secret_value()) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError("PROPBOT_JWT_SECRET must be set to at least 32 random characters.")
        self.settings = settings
        self.database = Database(settings.database_url)
        self.vector_store = VectorStore(settings.chroma_host, settings.chroma_port)
        openai_client = openai.OpenAI(
            api_key=settings.openai_api_key.get_secret_value() or _UNCONFIGURED_KEY,
            timeout=settings.openai_timeout_seconds,
            max_retries=settings.openai_max_retries,
        )
        self.llm_client = LLMClient(openai_client, settings.llm_model)
        self.embedding_client = EmbeddingClient(openai_client, settings.embedding_model)
