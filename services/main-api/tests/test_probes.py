from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout


class UnreachablePool:
    """Stands in for the app's pool when the database cannot be reached."""

    @asynccontextmanager
    async def connection(self, **_: object):  # accepts timeout=..., like the real one
        raise PoolTimeout("couldn't get a connection")
        yield  # unreachable, makes this an async generator


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"msg": "ok"}


def test_ready_returns_200_when_the_database_answers(client: TestClient) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"msg": "ready"}


def test_ready_returns_503_when_the_database_is_unreachable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from main import app  # not at module level: see conftest.py

    monkeypatch.setattr(app.state, "db_pool", UnreachablePool())

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"msg": "not_ready"}
