"""Structured extraction through JSON mode for OpenAI-compatible providers (decision I76)."""

import json

from pydantic import ValidationError

from app.ai.llm_client import _SCHEMA, LLMClient
from app.ai.llm_result import LLMResult
from app.core.errors import AiServiceUnavailableError


class JsonModeLLMClient(LLMClient):
    """Asks for a JSON object that follows the schema and validates it with the same Pydantic model.

    Implements FR-2.1, REL-5.
    """

    def extract_json(self, prompt: str, schema: type[_SCHEMA], instructions: str) -> LLMResult[_SCHEMA]:
        """Return the model's answer to `prompt`, validated against `schema`. Implements FR-2.1."""
        system = (
            f"{instructions}\nAnswer with one JSON object that follows this JSON Schema:\n"
            f"{json.dumps(schema.model_json_schema())}"
        )
        completion = self._call(
            lambda: self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            )
        )
        try:
            parsed = schema.model_validate_json(completion.choices[0].message.content or "")
        except ValidationError as error:
            raise AiServiceUnavailableError("The AI service returned no structured answer; please retry.") from error
        tokens = completion.usage.total_tokens if completion.usage else 0
        return LLMResult(parsed, tokens)
