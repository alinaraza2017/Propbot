"""Shared OpenAI call handling (REL-5)."""

import logging
from abc import ABC
from collections.abc import Callable
from typing import TypeVar

import openai

from app.core.errors import AiServiceUnavailableError

_RESULT = TypeVar("_RESULT")
_LOGGER = logging.getLogger(__name__)


class OpenAIService(ABC):  # noqa: B024 - shared base of LLMClient and EmbeddingClient, no abstract method needed
    """Base of the OpenAI wrappers: 60 s time-out, one retry, one error type.

    Every OpenAI failure becomes AiServiceUnavailableError, which the API shows
    as a visible error with a retry option. Implements REL-5, SI-1.
    """

    def __init__(self, client: openai.OpenAI, model: str) -> None:
        """Keep the configured OpenAI client (time-out and retries set by its factory) and model."""
        self._client = client
        self._model = model

    @property
    def model(self) -> str:
        """Name of the OpenAI model used."""
        return self._model

    def is_reachable(self) -> bool:
        """True when the API answers a model lookup (OPS-2)."""
        try:
            self._client.with_options(timeout=5.0, max_retries=0).models.retrieve(self._model)
        except openai.OpenAIError:
            return False
        return True

    def _call(self, operation: Callable[[], _RESULT]) -> _RESULT:
        try:
            return operation()
        except openai.OpenAIError as error:
            _LOGGER.warning("OpenAI call failed", extra={"event": type(error).__name__})
            raise AiServiceUnavailableError(
                "The AI service is unavailable or did not respond in time. Your saved data is unchanged; please retry."
            ) from error
