"""Reloj del sistema."""

from datetime import UTC

from prestamos.adapters.clock import SystemClock


def test_now_is_in_utc() -> None:
    assert SystemClock().now().tzinfo is UTC
