"""Configuración de la app, leída de variables de entorno y de `backend/.env`."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variables de entorno validadas al arrancar: si falta una obligatoria, la app no arranca.

    Cada campo se lee de la variable con el mismo nombre en mayúsculas
    (por ejemplo, `database_url` sale de `DATABASE_URL`).
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    database_url_test: str | None = None
    rate_limit_default: str = "100/minute"
    log_format: Literal["console", "json"] = "console"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración, leída una sola vez por proceso."""
    # pydantic-settings completa los campos obligatorios desde el entorno, y pyright no lo sabe.
    return Settings()  # pyright: ignore[reportCallIssue]
