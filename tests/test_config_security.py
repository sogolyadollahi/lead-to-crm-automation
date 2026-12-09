import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_example_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(
            APP_ENV="production",
            SECRET_KEY="replace-with-a-random-secret-at-least-32-characters",
        )


def test_production_accepts_generated_secret() -> None:
    settings = Settings(
        APP_ENV="production",
        SECRET_KEY="a-generated-secret-value-that-is-long-enough-123456",
    )
    assert settings.APP_ENV == "production"
