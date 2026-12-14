from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, IPvAnyAddress, field_validator


class UserBase(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class UserIn(UserBase):
    password: str = Field(min_length=8, max_length=64)


class UserOut(UserBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


class UserAuthenticated(UserBase):
    id: UUID
    password_hash: str


class SessionBase(BaseModel):
    user_id: UUID


class SessionIn(SessionBase):
    refresh_token_hash: str
    ip_address: IPvAnyAddress | None
    user_agent: str | None
    expires_at: datetime

class SessionOutDB(SessionBase):
    id: UUID
    expires_at: datetime

class SessionOut(SessionOutDB):
    refresh_token: str

class LoginData(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    access_token_expires_in: int
    refresh_expires_in: int
    session_id: UUID
