"""Alembic environment: migrations run as the owner role (D14)."""

from alembic import context
from sqlalchemy import create_engine

from app.core.settings import get_settings
from app.domain.entities import Base

target_metadata = Base.metadata


def run_migrations_online() -> None:
    """Apply migrations with the owner connection given in PROPBOT_MIGRATION_DATABASE_URL."""
    url = context.config.attributes.get("url") or get_settings().migration_database_url
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
