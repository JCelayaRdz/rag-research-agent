from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from auth.security import get_hasher

URL = "/api/v1/auth/register"
PASSWORD = "12345678"


def payload(email: str = "foo@example.com", password: str = PASSWORD) -> dict:
    return {"email": email, "password": password}


def count_users(conn: psycopg.Connection) -> int:
    row = conn.execute("SELECT count(*) FROM users").fetchone()
    assert row is not None
    return row[0]


def test_register_returns_201_with_the_public_fields(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    response = client.post(URL, json=payload())

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "created_at", "updated_at"}
    assert UUID(body["id"])
    assert body["email"] == "foo@example.com"


def test_register_never_returns_password_or_hash(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    response = client.post(URL, json=payload())

    assert PASSWORD not in response.text
    assert "argon2" not in response.text


def test_register_stores_lowercase_email_and_a_real_hash(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    client.post(URL, json=payload(email="Foo@Example.COM"))

    row = db_conn.execute("SELECT email, password_hash FROM users").fetchone()
    assert row is not None
    email, stored_hash = row
    assert email == "foo@example.com"
    assert stored_hash != PASSWORD
    assert get_hasher().verify(PASSWORD, stored_hash)


def test_register_ignores_a_client_supplied_id(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    chosen_id = str(uuid4())

    response = client.post(URL, json={**payload(), "id": chosen_id})

    assert response.status_code == 201
    assert response.json()["id"] != chosen_id


def test_two_different_emails_can_register(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    first = client.post(URL, json=payload(email="a@example.com"))
    second = client.post(URL, json=payload(email="b@example.com"))

    assert first.status_code == second.status_code == 201
    assert count_users(db_conn) == 2


@pytest.mark.parametrize("second_email", ["foo@example.com", "FOO@Example.com"])
def test_duplicate_email_returns_409(
    client: TestClient, db_conn: psycopg.Connection, second_email: str
) -> None:
    client.post(URL, json=payload(email="foo@example.com"))

    response = client.post(URL, json=payload(email=second_email))

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already in use"}
    assert count_users(db_conn) == 1


def test_conflict_response_does_not_echo_the_email(
    client: TestClient, db_conn: psycopg.Connection
) -> None:
    client.post(URL, json=payload())

    response = client.post(URL, json=payload())

    assert "foo@example.com" not in response.text


@pytest.mark.parametrize(
    "body",
    [
        payload(password="short"),
        payload(password="a" * 65),
        payload(email="not-an-email"),
        {"email": "foo@example.com"},
        {"password": PASSWORD},
        {},
    ],
    ids=[
        "password-too-short",
        "password-too-long",
        "invalid-email",
        "missing-password",
        "missing-email",
        "empty-body",
    ],
)
def test_invalid_input_returns_422_and_creates_nothing(
    client: TestClient, db_conn: psycopg.Connection, body: dict
) -> None:
    response = client.post(URL, json=body)

    assert response.status_code == 422
    assert count_users(db_conn) == 0
