import pytest
from pydantic import ValidationError

from auth.schemas import UserIn

VALID_PASSWORD = "12345678"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("foo@example.com", "foo@example.com"),
        ("Foo@example.com", "foo@example.com"),
        ("FOO@EXAMPLE.COM", "foo@example.com"),
        ("fOo.BaR+Tag@Example.Com", "foo.bar+tag@example.com"),
    ],
)
def test_email_is_normalized_to_lowercase(raw: str, expected: str) -> None:
    user = UserIn(email=raw, password=VALID_PASSWORD)

    assert user.email == expected


@pytest.mark.parametrize(
    "email",
    ["", "not-an-email", "missing-domain@", "@missing-local.com", "a b@example.com"],
)
def test_invalid_email_is_rejected(email: str) -> None:
    with pytest.raises(ValidationError):
        UserIn(email=email, password=VALID_PASSWORD)


@pytest.mark.parametrize("length", [8, 9, 64])
def test_password_length_within_limits_is_accepted(length: int) -> None:
    user = UserIn(email="foo@example.com", password="a" * length)

    assert len(user.password) == length


@pytest.mark.parametrize("length", [0, 7, 65])
def test_password_length_outside_limits_is_rejected(length: int) -> None:
    with pytest.raises(ValidationError):
        UserIn(email="foo@example.com", password="a" * length)


@pytest.mark.parametrize("missing", ["email", "password"])
def test_missing_field_is_rejected(missing: str) -> None:
    data = {"email": "foo@example.com", "password": VALID_PASSWORD}
    del data[missing]

    with pytest.raises(ValidationError):
        UserIn(**data)
