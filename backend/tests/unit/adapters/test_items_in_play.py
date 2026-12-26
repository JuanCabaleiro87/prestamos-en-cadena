"""Adaptador provisorio de objetos en juego (RN-08), hasta que existan los préstamos."""

from uuid import uuid7

from prestamos.adapters.persistence.items_in_play import NoItemsYet


async def test_nobody_has_items_in_play_yet() -> None:
    assert await NoItemsYet().has_items_in_play(uuid7(), uuid7()) is False
