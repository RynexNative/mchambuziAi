"""Runs against a real PostgreSQL + pgvector (DATABASE_URL). `pytest -m integration`."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from app.core.db import create_db_engine
from app.models import Base

pytestmark = pytest.mark.integration

BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def alembic_config() -> Config:
    return Config(str(BACKEND_DIR / "alembic.ini"))


@pytest.fixture(scope="module")
def migrated_engine(alembic_config: Config):
    from app.core.config import get_settings

    command.upgrade(alembic_config, "head")
    engine = create_db_engine(get_settings().database_url)
    yield engine
    engine.dispose()


def test_migrations_have_a_single_head(alembic_config: Config) -> None:
    assert len(ScriptDirectory.from_config(alembic_config).get_heads()) == 1


def test_every_model_table_exists(migrated_engine) -> None:
    assert set(Base.metadata.tables) <= set(inspect(migrated_engine).get_table_names())


def test_pgvector_extension_is_enabled(migrated_engine) -> None:
    with migrated_engine.connect() as connection:
        found = connection.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        ).scalar()
    assert found == 1


def test_models_and_migrations_do_not_drift(alembic_config: Config, migrated_engine) -> None:
    command.check(alembic_config)  # raises if autogenerate would emit operations
