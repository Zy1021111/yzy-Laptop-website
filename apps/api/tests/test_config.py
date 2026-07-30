def test_settings_use_safe_pagination_defaults():
    from app.core.config import Settings

    settings = Settings(_env_file=None)

    assert settings.default_page_size == 24
    assert settings.max_page_size == 100


def test_settings_reject_page_size_above_limit():
    import pytest
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None, max_page_size=101)
