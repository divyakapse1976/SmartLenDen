
from pathlib import Path

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


BASE_DIR = Path(__file__).resolve().parents[2]


class GoogleSettings(BaseSettings):

    GOOGLE_CLIENT_ID: str = ""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env.google",
        env_file_encoding="utf-8",
        extra="ignore",
    )


google_settings = GoogleSettings()
