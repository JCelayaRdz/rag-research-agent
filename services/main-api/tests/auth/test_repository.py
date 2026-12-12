from uuid import UUID

import psycopg
import pytest

from auth import repository
from auth.exceptions import EmailAlreadyExists
from auth.schemas import UserIn, UserOut

PASSWORD_HASH = "$argon2id$not-a-real-hash"


def make_user(email: str = "foo@example.com") -> UserIn:
    return UserIn(email=email, password="12345678")


async def test_register_returns_the_created_user(
    async_conn: psycopg.AsyncConnection,
) -> None:
    created = await repository.register(async_conn, make_user(), PASSWORD_HASH)

    assert isinstance(created, UserOut)
    assert isinstance(created.id, UUID)
    assert created.email == "foo@example.com"
    assert created.created_at is not None
    assert created.updated_at is not None


async def test_returned_user_does_not_expose_the_hash(
    async_conn: psycopg.AsyncConnection,
) -> None:
    created = await repository.register(async_conn, make_user(), PASSWORD_HASH)

    assert "password_hash" not in created.model_dump()
    assert "password" not in created.model_dump()


async def test_register_stores_the_given_hash(
    async_conn: psycopg.AsyncConnection,
) -> None:
    created = await repository.register(async_conn, make_user(), PASSWORD_HASH)

    cursor = await async_conn.execute(
        "SELECT email, password_hash FROM users WHERE id = %s", (created.id,)
    )
    assert await cursor.fetchone() == ("foo@example.com", PASSWORD_HASH)


async def test_duplicate_email_raises_email_already_exists(
    async_conn: psycopg.AsyncConnection,
) -> None:
    await repository.register(async_conn, make_user(), PASSWORD_HASH)

    with pytest.raises(EmailAlreadyExists):
        await repository.register(async_conn, make_user(), PASSWORD_HASH)

    cursor = await async_conn.execute("SELECT count(*) FROM users")
    assert await cursor.fetchone() == (1,)  # also proves the connection is usable


async def test_non_lowercase_email_hits_the_database_check(
    async_conn: psycopg.AsyncConnection,
) -> None:
    # Bypass pydantic's normalization to prove the DB constraint is the safety net.
    user = UserIn.model_construct(email="Foo@example.com", password="12345678")

    with pytest.raises(psycopg.errors.CheckViolation):
        await repository.register(async_conn, user, PASSWORD_HASH)

    cursor = await async_conn.execute("SELECT count(*) FROM users")
    assert await cursor.fetchone() == (0,)
