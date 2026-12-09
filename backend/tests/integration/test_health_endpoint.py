"""OPS-2: /health over HTTP."""

from tests.fakes.fake_database_probe import FakeDatabaseProbe


def test_ops2_health_reports_components(client, container) -> None:
    """OPS-2: PostgreSQL is probed for real; ChromaDB and OpenAI through the container's adapters."""
    container.llm_client = FakeDatabaseProbe(True)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "up", "api": "up", "postgresql": "up", "chromadb": "up", "openai": "up"}
