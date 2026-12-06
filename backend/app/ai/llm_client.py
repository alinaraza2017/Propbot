"""GPT-4o-mini structured extraction (Figure 3.26)."""

from typing import TypeVar

from pydantic import BaseModel

from app.ai.llm_result import LLMResult
from app.ai.openai_service import OpenAIService
from app.core.errors import AiServiceUnavailableError

_SCHEMA = TypeVar("_SCHEMA", bound=BaseModel)


class LLMClient(OpenAIService):
    """Sends structured-extraction prompts to GPT-4o-mini with a Pydantic output schema.

    Implements FR-2.1, REL-5 (timeoutSec = 60, one retry).
    """

    def extract_json(self, prompt: str, schema: type[_SCHEMA], instructions: str) -> LLMResult[_SCHEMA]:
        """Return the model's answer to `prompt` parsed into `schema`. Implements FR-2.1."""
        completion = self._call(
            lambda: self._client.beta.chat.completions.parse(
                model=self._model,
                temperature=0,
                response_format=schema,
                messages=[{"role": "system", "content": instructions}, {"role": "user", "content": prompt}],
            )
        )
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            raise AiServiceUnavailableError("The AI service returned no structured answer; please retry.")
        tokens = completion.usage.total_tokens if completion.usage else 0
        return LLMResult(parsed, tokens)
