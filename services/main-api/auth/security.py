import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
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


@lru_cache
def get_dummy_hash() -> str:
    return get_hasher().hash(password="dummypassword") #noqa S106


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)

def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def generate_access_token(
    payload: dict,
    expires_delta: timedelta,
    secret_key: str,
    jwt_algorithm: str
) -> str:
    payload_copy = payload.copy()
    payload_copy.update({"exp": datetime.now(tz=UTC) + expires_delta})

    return jwt.encode(
        payload=payload_copy,
        key=secret_key,
        algorithm=jwt_algorithm
    )
