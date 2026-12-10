"""Structured extraction through JSON mode for OpenAI-compatible providers (decision I76)."""

import json
from typing import Final

import openai
from pydantic import ValidationError

from app.ai.llm_client import _SCHEMA, LLMClient
from app.ai.llm_result import LLMResult
from app.ai.token_pacer import TokenPacer
from app.core.errors import AiServiceUnavailableError

# Rough size of a request before it is sent: four characters per token plus room for the answer.
_CHARS_PER_TOKEN: Final = 4
_EXPECTED_ANSWER_TOKENS: Final = 1500


class JsonModeLLMClient(LLMClient):
    """Asks for a JSON object that follows the schema and validates it with the same Pydantic model.

    Implements FR-2.1, REL-5.
    """

    def __init__(self, client: openai.OpenAI, model: str, pacer: TokenPacer, reasoning_effort: str) -> None:
        """Keep the client, the model, the token pacer and the optional reasoning effort."""
        super().__init__(client, model)
        self._pacer = pacer
        self._extra_body = {"reasoning_effort": reasoning_effort} if reasoning_effort else None

    def extract_json(self, prompt: str, schema: type[_SCHEMA], instructions: str) -> LLMResult[_SCHEMA]:
        """Return the model's answer to `prompt`, validated against `schema`. Implements FR-2.1."""
        system = (
            f"{instructions}\nAnswer with one JSON object that follows this JSON Schema:\n"
            f"{json.dumps(schema.model_json_schema())}"
        )
        self._pacer.wait_for((len(system) + len(prompt)) // _CHARS_PER_TOKEN + _EXPECTED_ANSWER_TOKENS)
        completion = self._call(
            lambda: self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                response_format={"type": "json_object"},
                extra_body=self._extra_body,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            )
        )
        tokens = completion.usage.total_tokens if completion.usage else 0
        self._pacer.record(tokens)
        try:
            parsed = schema.model_validate_json(completion.choices[0].message.content or "")
        except ValidationError as error:
            raise AiServiceUnavailableError("The AI service returned no structured answer; please retry.") from error
        return LLMResult(parsed, tokens)
