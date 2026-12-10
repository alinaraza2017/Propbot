"""Builds the LLM and embedding clients named by the settings (decision I76)."""

from typing import Final

import openai

from app.ai.embedding_client import EmbeddingClient
from app.ai.json_mode_llm_client import JsonModeLLMClient
from app.ai.llm_client import LLMClient
from app.ai.local_embedding_client import LocalEmbeddingClient
from app.ai.text_embedder import TextEmbedder
from app.ai.token_pacer import TokenPacer
from app.core.settings import OPENAI_BASE_URL, Settings

# Lets the application start without a key; every call then fails with the visible REL-5 error.
_UNCONFIGURED_KEY: Final = "not-configured"


class AiClientFactory:
    """Chooses the provider implementations from the settings. Implements SI-1, OPS-5."""

    def __init__(self, settings: Settings) -> None:
        """Keep the settings that name the providers, models, keys and limits."""
        self._settings = settings

    def llm_client(self) -> LLMClient:
        """Structured output on OpenAI; JSON mode on any other OpenAI-compatible provider."""
        settings = self._settings
        key = settings.llm_api_key.get_secret_value() or settings.openai_api_key.get_secret_value()
        client = self._openai(key, settings.llm_base_url)
        if settings.llm_base_url.rstrip("/") == OPENAI_BASE_URL:
            return LLMClient(client, settings.llm_model)
        pacer = TokenPacer(settings.llm_tokens_per_minute)
        return JsonModeLLMClient(client, settings.llm_model, pacer, settings.llm_reasoning_effort)

    def embedding_client(self) -> TextEmbedder:
        """text-embedding-3-small on OpenAI, or the local sentence-transformers model."""
        settings = self._settings
        if settings.embedding_provider == "local":
            return LocalEmbeddingClient(settings.local_embedding_model, settings.model_cache_dir)
        client = self._openai(settings.openai_api_key.get_secret_value(), OPENAI_BASE_URL)
        return EmbeddingClient(client, settings.embedding_model)

    def _openai(self, key: str, base_url: str) -> openai.OpenAI:
        return openai.OpenAI(
            api_key=key or _UNCONFIGURED_KEY,
            base_url=base_url,
            timeout=self._settings.openai_timeout_seconds,
            max_retries=self._settings.openai_max_retries,
        )
