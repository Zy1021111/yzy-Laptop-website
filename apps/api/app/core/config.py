from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = Field(default=8000, ge=1, le=65535)
    api_v1_prefix: str = "/api/v1"
    database_url: str | None = None
    redis_url: str | None = None
    web_origins: list[str] = ["http://localhost:3000"]
    admin_api_key: str | None = None
    crawler_api_token: str | None = None
    openapi_enabled: bool = True
    log_level: str = "INFO"
    default_page_size: int = Field(default=24, ge=1, le=100)
    max_page_size: int = Field(default=100, ge=1, le=100)

    @model_validator(mode="after")
    def validate_page_sizes(self) -> Settings:
        if self.default_page_size > self.max_page_size:
            raise ValueError("default_page_size cannot exceed max_page_size")
        return self
