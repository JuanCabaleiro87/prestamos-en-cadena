"""Configuración de la app, leída de variables de entorno y de `backend/.env`."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from prestamos.observability import LogFormat, LogLevel

# HS256 necesita una clave de al menos 256 bits para que no se pueda adivinar por fuerza bruta.
JWT_SECRET_MIN_LENGTH = 32


class Settings(BaseSettings):
    """Variables de entorno validadas al arrancar: si falta una obligatoria, la app no arranca.

    Cada campo se lee de la variable con el mismo nombre en mayúsculas
    (por ejemplo, `database_url` sale de `DATABASE_URL`).
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    database_url_test: str | None = None
    rate_limit_default: str = "100/minute"
    log_format: LogFormat = "console"
    log_level: LogLevel = "INFO"
    # Firma de los tokens de sesión. Tiene que coincidir con el JWT_SECRET del frontend.
    jwt_secret: str = Field(min_length=JWT_SECRET_MIN_LENGTH)
    # Solo se desactiva en desarrollo local, que corre sobre http.
    session_cookie_secure: bool = True
    # Intentos de login y de registro por IP (cada uno con su contador).
    auth_rate_limit: str = "5/minute"


@lru_cache
def get_settings() -> Settings:
    """Devuelve la configuración, leída una sola vez por proceso."""
    # pydantic-settings completa los campos obligatorios desde el entorno, y pyright no lo sabe.
    return Settings()  # pyright: ignore[reportCallIssue]
