from pathlib import Path

import pytest
from pydantic import ValidationError

from crawler.settings import Settings


def test_settings_accepts_explicit_values(tmp_path: Path) -> None:
    settings = Settings(
        redis_url="redis://localhost:6379/0",
        api_base_url="https://api.example.test",
        api_token="token",
        artifact_root=tmp_path,
        user_agent="LaptopCatalogBot/1.0 (+mailto:ops@example.com)",
    )
    assert settings.http_timeout_seconds == 30
    assert settings.artifact_root == tmp_path


def test_settings_rejects_user_agent_without_contact(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        Settings(
            redis_url="redis://localhost:6379/0",
            api_base_url="https://api.example.test",
            api_token="token",
            artifact_root=tmp_path,
            user_agent="Mozilla/5.0",
        )
