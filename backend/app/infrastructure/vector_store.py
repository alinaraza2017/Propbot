"""ChromaDB access (SI-3, Table 3.13)."""

import uuid

import chromadb

from app.core.errors import StorageUnavailableError

COLLECTION_PREFIX = "kb_"


class VectorStore:
    """Wraps the ChromaDB server; every collection is named after its org_id.

    Phase 1 only creates the organisation's collection (Figure 3.45) and
    reports reachability. Implements FR-12.1, FR-12.2, OPS-2.
    """

    def __init__(self, host: str, port: int) -> None:
        """Remember where the ChromaDB container listens."""
        self._host = host
        self._port = port

    def create_collection(self, org_id: uuid.UUID) -> str:
        """Create the knowledge-base collection kb_<org_id> and return its name. Implements FR-12.2."""
        name = f"{COLLECTION_PREFIX}{org_id.hex}"
        try:
            self._client().get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})
        except Exception as error:  # noqa: BLE001 - the HTTP client raises several unrelated types
            raise StorageUnavailableError("The vector store is unavailable; the workspace was not created.") from error
        return name

    def is_reachable(self) -> bool:
        """True when the ChromaDB heartbeat answers (OPS-2)."""
        try:
            self._client().heartbeat()
        except Exception:  # noqa: BLE001 - any failure means 'down' for the health check
            return False
        return True

    def _client(self) -> chromadb.ClientAPI:
        return chromadb.HttpClient(host=self._host, port=self._port)
