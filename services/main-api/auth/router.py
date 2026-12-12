import logging
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from dependencies import get_db

from . import repository
from .exceptions import EmailAlreadyExists
from .schemas import UserIn, UserOut
from .security import hash_password_async

logger = logging.getLogger(__name__)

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
                    "example": {"detail": "Email is already in use."}
                }
            },
        }
    }
)
async def register(
    user: UserIn,
    conn: Annotated[psycopg.AsyncConnection, Depends(get_db)]
) -> UserOut:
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

