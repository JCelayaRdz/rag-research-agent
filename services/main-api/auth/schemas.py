from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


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
