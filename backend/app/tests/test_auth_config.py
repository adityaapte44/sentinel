import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.auth import UserCreate


@pytest.mark.parametrize("key", ["change-me-in-production", "change-me-to-a-long-random-string", ""])
def test_placeholder_secret_key_is_refused_outside_development(key):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ENV="production", SECRET_KEY=key)
    Settings(_env_file=None, ENV="development", SECRET_KEY=key or "change-me-in-production")


@pytest.mark.parametrize("password", ["short", "é" * 40])
def test_unusable_passwords_are_a_validation_error(password):
    with pytest.raises(ValidationError):
        UserCreate(email="a@example.com", full_name="A", password=password)
