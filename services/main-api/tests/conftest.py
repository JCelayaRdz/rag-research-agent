"""Shared fixtures.

Integration tests run against a real PostgreSQL (pgvector) started by
testcontainers, with the Alembic migrations applied. Nothing here starts
Docker unless a test asks for the `database_url` fixture (directly or through
another fixture); such tests are marked `integration` automatically.

Never import `main` or `settings` at module level in a test file: they read
DATABASE_URL when first used, and it must point at the container by then.
"""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from testcontainers.community.postgres import PostgresContainer

APP_ROOT = Path(__file__).resolve().parents[1]
POSTGRES_IMAGE = "pgvector/pgvector:pg16"  # same image as compose.yml


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "database_url" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.integration)


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    """Alembic configuration from pyproject.toml ([tool.alembic])."""
    return Config(toml_file=APP_ROOT / "pyproject.toml")


@pytest.fixture(scope="session")
def database_url(alembic_config: Config) -> Iterator[str]:
    """Start PostgreSQL once per test session and apply all migrations."""
    from settings import get_settings

    container = PostgresContainer(
        POSTGRES_IMAGE,
        username="test",
        password="test",
        dbname="test",
        driver=None,  # plain "postgresql://" URL, as the app and psycopg expect
    )
    with container, pytest.MonkeyPatch.context() as monkeypatch:
        url = container.get_connection_url()
        monkeypatch.setenv("DATABASE_URL", url)
        monkeypatch.setenv(
            "JWT_SECRET",
            "test-only-secret-not-for-production-0123456789"
        )
        monkeypatch.setenv("JWT_ALG", "HS256")
        monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
        monkeypatch.setenv("REFRESH_TOKEN_EXPIRE_DAYS", "7")
        get_settings.cache_clear()
        # Guard: never run the suite against a database from .env / the shell.
        assert str(get_settings().DATABASE_URL) == url

        command.upgrade(alembic_config, "head")
        yield url

    get_settings.cache_clear()


@pytest.fixture
def clean_database(database_url: str) -> str:
    """Give the test an empty `users` table."""
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute("TRUNCATE users CASCADE")
    return database_url


@pytest.fixture
def db_conn(clean_database: str) -> Iterator[psycopg.Connection]:
    """Synchronous connection to inspect the database from a test."""
    with psycopg.connect(clean_database, autocommit=True) as conn:
        yield conn


@pytest.fixture
async def async_conn(clean_database: str) -> AsyncIterator[psycopg.AsyncConnection]:
    """Async connection to hand to repository functions."""
    async with await psycopg.AsyncConnection.connect(
        clean_database, autocommit=True
    ) as conn:
        yield conn


@pytest.fixture(scope="session")
def client(database_url: str) -> Iterator[TestClient]:
    """The real app (lifespan included) pointed at the test database."""
    from main import app  # imported only now, after DATABASE_URL is set

    with TestClient(app, client=("127.0.0.1", 5000)) as test_client:
        yield test_client
