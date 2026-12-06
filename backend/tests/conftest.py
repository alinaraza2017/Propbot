"""Shared pytest fixtures: a migrated PostgreSQL test database and an app wired with fakes."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.ai.entity_extractor import EntityExtractor
from app.ai.evidence_matcher import EvidenceMatcher
from app.api.app_container import AppContainer
from app.core.settings import Settings
from app.infrastructure.migration_runner import MigrationRunner
from app.main import create_app
from app.security.file_signature import FileSignature
from app.security.upload_validator import UploadValidator
from tests.fakes.fake_embedding_client import FakeEmbeddingClient
from tests.fakes.fake_llm_client import FakeLLMClient
from tests.fakes.fake_malware_scanner import FakeMalwareScanner
from tests.fakes.fake_notification_service import FakeNotificationService
from tests.fakes.fake_reranker import FakeReranker
from tests.fakes.fake_section_classifier import FakeSectionClassifier
from tests.fakes.fake_vector_store import FakeVectorStore
from tests.support.account_factory import AccountFactory
from tests.support.api_session import ApiSession
from tests.support.blank_spacy import blank_spacy_loader
from tests.support.project_factory import ProjectFactory

_SERVER_URL = os.environ.get(
    "PROPBOT_TEST_SERVER_URL", "postgresql+psycopg://propbot_owner:propbot_owner@localhost:5432"
)
_APP_PASSWORD = os.environ.get("PROPBOT_TEST_APP_PASSWORD", "propbot_app")
_TEST_DB = "propbot_test"


@pytest.fixture(scope="session")
def database_urls() -> Iterator[tuple[str, str]]:
    """Create a fresh test database, migrate it as the owner and return (owner_url, app_url)."""
    admin = create_engine(f"{_SERVER_URL}/postgres", isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {_TEST_DB} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {_TEST_DB}"))
    owner_url = f"{_SERVER_URL}/{_TEST_DB}"
    owner = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    with owner.connect() as connection:
        connection.execute(text("GRANT USAGE ON SCHEMA public TO propbot_app"))
    MigrationRunner(owner_url).upgrade()
    server = make_url(_SERVER_URL)
    app_url = server.set(username="propbot_app", password=_APP_PASSWORD, database=_TEST_DB)
    yield owner_url, app_url.render_as_string(hide_password=False)
    owner.dispose()
    admin.dispose()


@pytest.fixture
def owner_engine(database_urls: tuple[str, str]):
    """Owner connection used only to reset data between tests."""
    engine = create_engine(database_urls[0], isolation_level="AUTOCOMMIT")
    yield engine
    engine.dispose()


@pytest.fixture
def clean_database(owner_engine) -> None:
    """Empty every table before a test."""
    with owner_engine.connect() as connection:
        tables = connection.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'")
        ).scalars()
        connection.execute(text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE"))


@pytest.fixture
def settings(database_urls: tuple[str, str], tmp_path: Path) -> Settings:
    """Settings of the application role pointing at the test database and a temporary vault."""
    return Settings(
        database_url=database_urls[1],
        migration_database_url=database_urls[0],
        jwt_secret="test-secret-test-secret-test-secret-0123",
        vault_root=tmp_path / "vault",
        log_dir=tmp_path / "logs",
        bcrypt_rounds=4,
    )


@pytest.fixture
def container(settings: Settings, clean_database: None) -> Iterator[AppContainer]:
    """Real database, fakes for every external service."""
    app_container = AppContainer(settings)
    app_container.vector_store = FakeVectorStore()
    app_container.notifications = FakeNotificationService()
    app_container.upload_validator = UploadValidator(settings.max_upload_mb, FakeMalwareScanner(), FileSignature())
    app_container.entity_extractor = EntityExtractor(blank_spacy_loader(settings.config_dir), app_container.unit_table)
    app_container.rfp_pipeline = app_container.build_rfp_pipeline(
        FakeSectionClassifier(), app_container.entity_extractor
    )
    app_container.llm_client = FakeLLMClient()
    app_container.evidence_matcher = EvidenceMatcher(FakeEmbeddingClient(), FakeReranker(), settings.retrieval_top_k)
    yield app_container
    app_container.database.engine.dispose()


@pytest.fixture
def client(settings: Settings, container: AppContainer) -> TestClient:
    """HTTP client of the API wired with the test container."""
    return TestClient(create_app(settings, container))


@pytest.fixture
def session(container: AppContainer) -> Iterator[Session]:
    """A session of the application role."""
    db_session = container.database.session()
    yield db_session
    db_session.close()


@pytest.fixture
def accounts(session: Session, container: AppContainer) -> AccountFactory:
    """Factory of organisations and active users."""
    return AccountFactory(session, container.password_hasher)


@pytest.fixture
def api(client: TestClient) -> ApiSession:
    """Signs users in through the API."""
    return ApiSession(client)


@pytest.fixture
def outbox(container: AppContainer) -> FakeNotificationService:
    """Emails the application sent during the test."""
    return container.notifications


@pytest.fixture
def projects(session: Session) -> ProjectFactory:
    """Factory of indexed projects."""
    return ProjectFactory(session)
