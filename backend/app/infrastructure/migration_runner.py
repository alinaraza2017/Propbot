"""Applies Alembic migrations as the owner role (OPS-4, D14)."""

from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.settings import BACKEND_ROOT


class MigrationRunner:
    """Upgrades the database schema to the latest revision. Implements OPS-4."""

    def __init__(self, owner_database_url: str, alembic_ini: Path = BACKEND_ROOT / "alembic.ini") -> None:
        """Keep the owner connection URL and the Alembic configuration file."""
        self._url = owner_database_url
        self._alembic_ini = alembic_ini

    def upgrade(self) -> None:
        """Run `alembic upgrade head` with the owner credentials."""
        config = Config(str(self._alembic_ini))
        config.set_main_option("script_location", str(self._alembic_ini.parent / "alembic"))
        config.attributes["url"] = self._url
        command.upgrade(config, "head")
