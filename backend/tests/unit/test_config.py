"""Validación de la configuración al arrancar."""

import pytest
from pydantic import ValidationError

from prestamos.config import Settings

DATABASE_URL = "postgresql+asyncpg://usuario:clave@localhost:5433/prestamos"
VALID_SECRET = "s" * 32


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Saca del entorno las variables que estos tests controlan, para que no dependan de él."""
    for name in ("JWT_SECRET", "SESSION_COOKIE_SECURE", "AUTH_RATE_LIMIT"):
        monkeypatch.delenv(name, raising=False)


def build_settings(**values: object) -> Settings:
    # `_env_file=None` evita leer backend/.env: el test usa solo los valores que recibe.
    return Settings(_env_file=None, database_url=DATABASE_URL, **values)  # pyright: ignore[reportCallIssue] los campos llegan por **values


def test_jwt_secret_is_required() -> None:
    with pytest.raises(ValidationError, match="jwt_secret"):
        build_settings()


def test_jwt_secret_needs_at_least_32_characters() -> None:
    with pytest.raises(ValidationError, match="jwt_secret"):
        build_settings(jwt_secret="s" * 31)


def test_defaults_are_secure() -> None:
    settings = build_settings(jwt_secret=VALID_SECRET)

    assert settings.session_cookie_secure is True
    assert settings.auth_rate_limit == "5/minute"
