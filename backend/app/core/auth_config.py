
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


BASE_DIR = Path(__file__).resolve().parents[2]


class AuthSettings(BaseSettings):

    JWT_SECRET_KEY: SecretStr

    JWT_ALGORITHM: Literal["HS256"] = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        ge=5,
        le=60,
    )

    JWT_ISSUER: str = "SmartLenDen"

    JWT_AUDIENCE: str = "SmartLenDen-Web"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env.auth",
        env_file_encoding="utf-8",
        extra="ignore",
    )


auth_settings = AuthSettings()


if len(
    auth_settings.JWT_SECRET_KEY.get_secret_value()
) < 64:

    raise ValueError(
        "JWT secret key must contain "
        "at least 64 characters."
    )
