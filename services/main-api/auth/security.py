import asyncio
from functools import lru_cache

from pwdlib import PasswordHash


@lru_cache
def get_hasher() -> PasswordHash:
    return PasswordHash.recommended()


def _hash_password(password: str) -> str:
    return get_hasher().hash(password=password)


def _verify_password(password: str, hashed_password: str) -> bool:
    return get_hasher().verify(password=password, hash=hashed_password)


async def hash_password_async(password: str) -> str:
    return await asyncio.to_thread(_hash_password, password)


async def verify_password_async(password: str, hashed_password: str) -> bool:
    return await asyncio.to_thread(_verify_password, password, hashed_password)
