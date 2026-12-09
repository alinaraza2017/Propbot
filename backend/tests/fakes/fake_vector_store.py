"""Test double of VectorStore."""

import uuid


class FakeVectorStore:
    """Records created collections instead of calling ChromaDB."""

    def __init__(self, is_up: bool = True) -> None:
        """Start with no collections."""
        self.collections: list[str] = []
        self._is_up = is_up

    def create_collection(self, org_id: uuid.UUID) -> str:
        """Remember the collection name."""
        name = f"kb_{org_id.hex}"
        self.collections.append(name)
        return name

    def is_reachable(self) -> bool:
        """Return the configured state."""
        return self._is_up
