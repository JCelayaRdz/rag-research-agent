import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer

from dependencies import get_db
from settings import get_settings

from . import repository
from .exceptions import EmailAlreadyExists
from .schemas import LoginData, SessionIn, UserIn, UserOut
from .security import (
    generate_access_token,
    generate_refresh_token,
    get_dummy_hash,
    hash_password_async,
    hash_refresh_token,
    verify_password_async,
)

settings = get_settings()

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "The resource already exists.",
            "content": {
                "application/json": {
                    "example": {"detail": "Email already in use"}
                }
            },
        }
    }
)
async def register(
    user: UserIn,
    conn: Annotated[psycopg.AsyncConnection, Depends(get_db)]
) -> UserOut:
    """
    Create a new user account.

    The **email** must not be registered yet. It is stored in lowercase, so it is
    case-insensitive. The **password** must be between 8 and 64 characters.

    Returns the created user, without the password. Registering does not log the
    user in.
    """
    password_hash = await hash_password_async(user.password)
    try:
        user_registered = await repository.register(
            conn=conn,
            user=user,
            password_hash=password_hash
        )
        logger.info("User registered successfully")
        return user_registered
    except EmailAlreadyExists as e:
        logger.info("Email already in use")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already in use"
        ) from e


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    summary="Log in with email and password",
    response_description=(
        "Access token and its lifetime in seconds. The refresh token goes in a cookie."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect email or password.",
            "content": {
                "application/json": {
                    "example": {"detail": "Incorrect username or password"}
                }
            },
        }
    }
)
async def login(
    email: Annotated[str, Form(alias="username")],
    password: Annotated[str, Form()],
    conn: Annotated[psycopg.AsyncConnection, Depends(get_db)],
    request: Request,
    response: Response
) -> LoginData:
    """
    Authenticate a user and open a new session.

    Send the credentials as form data (not JSON), with the **email** in the
    `username` field.

    The access token is a JWT, returned in the body, to send as
    `Authorization: Bearer <token>`.

    The refresh token is an opaque value tied to the session. It is **not** in the
    body: it is set in the `refresh_token` cookie (`HttpOnly`, `Secure`,
    `SameSite=Strict`, `Path=/api/v1/auth`), so scripts cannot read it and the
    browser sends it back only to the auth endpoints.
    """
    user = await repository.get_user(conn=conn, email=email.lower())

    password_matches = await verify_password_async(
        password=password,
        hashed_password=user.password_hash if user else get_dummy_hash()
    )

    if not password_matches or not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_ttl = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_ttl = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    refresh_token = generate_refresh_token()
    session = await repository.create_session(
        conn=conn,
        session=SessionIn(
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(refresh_token),
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            expires_at=datetime.now(tz=UTC) + refresh_ttl
        )
    )

    access_token = generate_access_token(
        payload={
            "sub": str(user.id),
            "iat": datetime.now(tz=UTC),
            "sid": str(session.id)
        },
        expires_delta=access_ttl,
        secret_key=settings.JWT_SECRET.get_secret_value(),
        jwt_algorithm=settings.JWT_ALG
    )

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        max_age=int(refresh_ttl.total_seconds()),
        path="/api/v1/auth",
    )

    return LoginData(
        access_token=access_token,
        token_type="bearer", #noqa S106
        expires_in=int(access_ttl.total_seconds()),
    )
