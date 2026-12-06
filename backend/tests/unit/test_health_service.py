"""OPS-2: health check reports each component."""

from app.services.health_service import HealthService
from tests.fakes.fake_database_probe import FakeDatabaseProbe
from tests.fakes.fake_vector_store import FakeVectorStore


def test_ops2_all_components_up() -> None:
    """OPS-2: every dependency reachable gives status up."""
    report = HealthService(FakeDatabaseProbe(True), FakeVectorStore(True), FakeDatabaseProbe(True)).check()
    assert report == {"status": "up", "api": "up", "postgresql": "up", "chromadb": "up", "openai": "up"}


def test_ops2_openai_down_is_degraded_not_down() -> None:
    """OPS-2, REL-5: an OpenAI outage degrades but must not restart the API."""
    report = HealthService(FakeDatabaseProbe(True), FakeVectorStore(True), FakeDatabaseProbe(False)).check()
    assert report["status"] == "degraded"
    assert report["openai"] == "down"


def test_ops2_database_down_is_down() -> None:
    """OPS-2: the API cannot serve without PostgreSQL."""
    report = HealthService(FakeDatabaseProbe(False), FakeVectorStore(True), FakeDatabaseProbe(True)).check()
    assert report["status"] == "down"
