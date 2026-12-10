"""Temporary LLM and embedding provider switch (decision I76). No test calls a real API."""

from types import SimpleNamespace

import pytest
from pydantic import BaseModel, SecretStr

from app.ai.ai_client_factory import AiClientFactory
from app.ai.embedding_client import EmbeddingClient
from app.ai.json_mode_llm_client import JsonModeLLMClient
from app.ai.llm_client import LLMClient
from app.ai.local_embedding_client import LocalEmbeddingClient
from app.ai.token_pacer import TokenPacer
from app.core.errors import AiServiceUnavailableError
from app.core.settings import Settings


class _Answer(BaseModel):
    name: str


class _FakeCompletions:
    def __init__(self, content: str) -> None:
        self.content = content
        self.requests: list[dict] = []

    def create(self, **request):
        self.requests.append(request)
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=SimpleNamespace(total_tokens=7))


def _json_client(content: str) -> tuple[JsonModeLLMClient, _FakeCompletions]:
    completions = _FakeCompletions(content)
    transport = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    client = JsonModeLLMClient(transport, "model", TokenPacer(0), "low")
    return client, completions


def test_default_settings_keep_openai_structured_output_and_embeddings_si_1():
    """SI-1, CON-3: with nothing set, the approved OpenAI clients and models are built."""
    factory = AiClientFactory(Settings(_env_file=None))
    llm = factory.llm_client()
    assert type(llm) is LLMClient
    assert llm.model == "gpt-4o-mini"
    embedding = factory.embedding_client()
    assert isinstance(embedding, EmbeddingClient)
    assert embedding.model == "text-embedding-3-small"


def test_other_provider_uses_json_mode_and_local_embeddings_fr_2_1_fr_3_9():
    """FR-2.1, FR-3.9: another base URL selects JSON mode; the local provider needs no API."""
    settings = Settings(
        _env_file=None,
        llm_api_key=SecretStr("test-key"),
        llm_base_url="https://llm.example/v1",
        llm_model="some/model",
        embedding_provider="local",
    )
    factory = AiClientFactory(settings)
    assert isinstance(factory.llm_client(), JsonModeLLMClient)
    assert isinstance(factory.embedding_client(), LocalEmbeddingClient)


def test_json_mode_validates_the_answer_with_the_schema_fr_2_1():
    """FR-2.1: the JSON answer is parsed into the Pydantic schema, which is also sent in the instructions."""
    client, completions = _json_client('{"name": "Company profile"}')
    result = client.extract_json("text", _Answer, "Find documents.")
    assert (result.value.name, result.tokens) == ("Company profile", 7)
    assert completions.requests[0]["response_format"] == {"type": "json_object"}
    assert completions.requests[0]["extra_body"] == {"reasoning_effort": "low"}
    assert '"name"' in completions.requests[0]["messages"][0]["content"]


def test_json_mode_rejects_an_answer_outside_the_schema_rel_5():
    """REL-5: an invalid answer is a visible error, with no second call."""
    client, completions = _json_client('{"title": "x"}')
    with pytest.raises(AiServiceUnavailableError):
        client.extract_json("text", _Answer, "Find documents.")
    assert len(completions.requests) == 1


def test_local_embeddings_keep_input_order_and_use_no_tokens_fr_3_9(tmp_path):
    """FR-3.9: the local client returns one vector per text and records no tokens."""
    client = LocalEmbeddingClient("local-model", tmp_path)
    client._model = SimpleNamespace(encode=lambda texts, **_: [[float(len(text)), 0.0] for text in texts])
    result = client.embed(["a", "abc"])
    assert result.vectors == [[1.0, 0.0], [3.0, 0.0]]
    assert result.tokens == 0
