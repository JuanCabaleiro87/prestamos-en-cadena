"""Eventos de log de autenticación, sin datos sensibles."""

from httpx import AsyncClient
from structlog.testing import capture_logs

from tests.integration.auth_helpers import PASSWORD, login, register


async def test_auth_events_are_logged(client: AsyncClient) -> None:
    with capture_logs() as logs:
        await register(client, "Juan_99")
        await login(client, "juan_99")
        await login(client, "juan_99", "otra-clave-larga")

    auth_events = [(log["action"], log["username"]) for log in logs if log["event"] == "auth"]
    assert auth_events == [
        ("registered", "juan_99"),
        ("login_succeeded", "juan_99"),
        ("login_failed", "juan_99"),
    ]


async def test_no_event_contains_the_password(client: AsyncClient) -> None:
    with capture_logs() as logs:
        await register(client, "juan_99")
        await register(client, "juan_99", password="corta")
        await login(client, "juan_99")
        await login(client, "nadie", "otra-clave-larga")

    logged_text = repr(logs)
    assert logs
    assert PASSWORD not in logged_text
    assert "otra-clave-larga" not in logged_text
    assert "corta" not in logged_text
