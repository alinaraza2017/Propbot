"""Health check of the API and its dependencies (OPS-2)."""

from app.ai.llm_client import LLMClient
from app.infrastructure.database import Database
from app.infrastructure.vector_store import VectorStore


class HealthService:
    """Reports API, PostgreSQL, ChromaDB and OpenAI connectivity. Implements OPS-2, REL-1."""

    def __init__(self, database: Database, vector_store: VectorStore, llm_client: LLMClient) -> None:
        """Keep the dependencies to probe."""
        self._database = database
        self._vector_store = vector_store
        self._llm_client = llm_client

    def check(self) -> dict[str, str]:
        """Return 'up' or 'down' per component; 'status' is 'down' only when the API cannot serve (database down).

        ChromaDB and OpenAI outages degrade the service but must not restart the
        container, because non-AI functions stay available (REL-5).
        """
        components = {
            "api": "up",
            "postgresql": _state(self._database.is_reachable()),
            "chromadb": _state(self._vector_store.is_reachable()),
            "openai": _state(self._llm_client.is_reachable()),
        }
        degraded = "down" in (components["chromadb"], components["openai"])
        overall = "down" if components["postgresql"] == "down" else "degraded" if degraded else "up"
        return {"status": overall, **components}


def _state(is_up: bool) -> str:
    return "up" if is_up else "down"
