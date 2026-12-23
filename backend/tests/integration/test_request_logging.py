"""Registro estructurado de cada request."""

import json

import pytest
from httpx import AsyncClient
from structlog.testing import capture_logs

from prestamos.config import Settings
from prestamos.main import create_app
from tests.http_client import running_client

SENSITIVE_HEADERS = {"Authorization": "Bearer token-secreto", "Cookie": "session=cookie-secreta"}


async def test_each_request_is_logged_with_method_path_status_and_duration(
    client: AsyncClient,
) -> None:
    with capture_logs() as logs:
        await client.get("/api/health", headers=SENSITIVE_HEADERS)

    request_logs = [log for log in logs if log["event"] == "request"]
    assert len(request_logs) == 1
    log = request_logs[0]
    assert log["method"] == "GET"
    assert log["path"] == "/api/health"
    assert log["status_code"] == 200
    assert isinstance(log["duration_ms"], float)
    assert log["duration_ms"] >= 0


async def test_request_log_never_includes_credentials(client: AsyncClient) -> None:
    with capture_logs() as logs:
        await client.get("/api/health", headers=SENSITIVE_HEADERS)

    logged = str(logs)
    assert "token-secreto" not in logged
    assert "cookie-secreta" not in logged


async def test_json_format_emits_one_json_object_per_line(
    test_settings: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    settings = test_settings.model_copy(update={"log_format": "json"})
    async with running_client(create_app(settings)) as client:
        await client.get("/api/health")

    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    events = [json.loads(line) for line in lines]
    request_event = next(event for event in events if event["event"] == "request")
    assert request_event["path"] == "/api/health"
    assert request_event["level"] == "info"
    assert "timestamp" in request_event
