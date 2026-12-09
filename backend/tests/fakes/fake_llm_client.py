"""Test double of LLMClient."""

from pydantic import BaseModel

from app.ai.llm_result import LLMResult
from app.core.errors import AiServiceUnavailableError


class FakeLLMClient:
    """Returns prepared answers instead of calling GPT-4o-mini and records the prompts."""

    model = "fake-gpt"

    def __init__(self, answer: BaseModel | None = None, tokens: int = 100, is_failing: bool = False) -> None:
        """Answer every call with `answer` (or fail like an OpenAI outage)."""
        self.answer = answer
        self.tokens = tokens
        self.is_failing = is_failing
        self.prompts: list[str] = []

    def extract_json(self, prompt: str, schema: type[BaseModel], instructions: str) -> LLMResult:
        """Record the prompt and return the prepared answer."""
        assert instructions
        self.prompts.append(prompt)
        if self.is_failing:
            raise AiServiceUnavailableError(
                "The AI service is unavailable. Your saved data is unchanged; please retry."
            )
        return LLMResult(self.answer if self.answer is not None else schema(documents=[]), self.tokens)

    def is_reachable(self) -> bool:
        """Always reachable."""
        return True
