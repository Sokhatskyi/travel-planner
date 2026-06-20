import pytest
from pydantic import ValidationError

from app.core.config import Settings

DB_URL = "postgresql+asyncpg://u:p@localhost/db"


def test_password_is_required(monkeypatch):
    monkeypatch.delenv("BASIC_AUTH_PASSWORD", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL=DB_URL)


def test_password_accepted_when_provided():
    settings = Settings(
        _env_file=None, DATABASE_URL=DB_URL, BASIC_AUTH_PASSWORD="secret"
    )
    assert settings.BASIC_AUTH_PASSWORD == "secret"
    assert settings.BASIC_AUTH_USERNAME == "admin"
