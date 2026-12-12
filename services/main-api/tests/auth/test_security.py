from auth.security import hash_password_async, verify_password_async

PASSWORD = "correct horse battery staple"


async def test_hash_is_not_the_plain_password() -> None:
    hashed = await hash_password_async(PASSWORD)

    assert hashed != PASSWORD
    assert hashed.startswith("$argon2id$")


async def test_same_password_produces_different_hashes() -> None:
    first = await hash_password_async(PASSWORD)
    second = await hash_password_async(PASSWORD)

    assert first != second


async def test_verify_accepts_the_correct_password() -> None:
    hashed = await hash_password_async(PASSWORD)

    assert await verify_password_async(PASSWORD, hashed) is True


async def test_verify_rejects_a_wrong_password() -> None:
    hashed = await hash_password_async(PASSWORD)

    assert await verify_password_async("not the password", hashed) is False


async def test_verify_is_case_sensitive() -> None:
    hashed = await hash_password_async(PASSWORD)

    assert await verify_password_async(PASSWORD.upper(), hashed) is False
