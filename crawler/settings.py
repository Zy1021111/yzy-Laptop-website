from functools import lru_cache
from pathlib import Path

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CRAWLER_",
        env_file=".env",
        extra="ignore",
    )

    redis_url: str
    redis_coordination_url: str | None = None
    redis_cache_url: str | None = None
    api_base_url: AnyHttpUrl
    api_token: SecretStr
    artifact_root: Path = Path("/data/artifacts")
    user_agent: str = Field(min_length=12)
    http_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    http_max_response_bytes: int = Field(default=10_000_000, gt=0, le=100_000_000)

    @field_validator("user_agent")
    @classmethod
    def require_contact(cls, value: str) -> str:
        if "mailto:" not in value:
            raise ValueError("user_agent must contain a mailto contact")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
