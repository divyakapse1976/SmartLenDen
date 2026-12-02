
from uuid import UUID
from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator,
)


class RegisterRequest(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=150,
    )

    email: EmailStr = Field(
        max_length=255,
    )

    password: str = Field(
        min_length=12,
        max_length=128,
    )

    @field_validator("full_name", mode="before")
    @classmethod
    def validate_name(cls, value):

        if isinstance(value, str):
            value = " ".join(value.split())

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        return str(value).strip().lower()


class LoginRequest(BaseModel):

    email: EmailStr = Field(
        max_length=255,
    )

    password: str = Field(
        min_length=1,
        max_length=128,
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        return str(value).strip().lower()


class UserResponse(BaseModel):

    id: UUID

    full_name: str

    email: EmailStr | None

    account_type: str

    theme: str

    is_active: bool

    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AuthResponse(BaseModel):

    access_token: str

    token_type: str = "bearer"

    expires_in: int

    user: UserResponse


class MessageResponse(BaseModel):

    message: str
