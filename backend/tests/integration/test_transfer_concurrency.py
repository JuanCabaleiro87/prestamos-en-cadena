"""Operaciones simultáneas sobre un mismo objeto: las ordena PostgreSQL (ver ADR 0006).

Todo lo que cambia un objeto o su pedido bloquea primero la fila del objeto. Salir de un
grupo bloquea además la membresía, que pedir bloquea en modo compartido. En cada carrera
puede ganar cualquiera de las dos operaciones: las dos salidas tienen que ser válidas.
"""

import asyncio

from fastapi import status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Circle, create_item, join, request_item

RACE_ROUNDS = 5
CREATED, OK, NO_CONTENT = status.HTTP_201_CREATED, status.HTTP_200_OK, status.HTTP_204_NO_CONTENT
NOT_FOUND, CONFLICT = status.HTTP_404_NOT_FOUND, status.HTTP_409_CONFLICT


async def active_transfers(engine: AsyncEngine) -> int:
    async with engine.connect() as connection:
        count = await connection.scalar(
            text("SELECT count(*) FROM transfers WHERE status IN ('pending', 'approved')")
        )
    return int(count or 0)


async def test_two_requests_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await create_item(circle.lucia, f"Catán {round_number}", circle.group_id)

        responses = await asyncio.gather(
            circle.mati.client.post(f"/api/items/{item_id}/transfers"),
            circle.ana.client.post(f"/api/items/{item_id}/transfers"),
        )

        assert sorted(r.status_code for r in responses) == [CREATED, CONFLICT]
        assert await active_transfers(engine) == round_number + 1


async def test_cancel_and_confirm_at_the_same_time(circle: Circle) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await create_item(circle.lucia, f"Catán {round_number}", circle.group_id)
        transfer_id = await request_item(circle.mati, item_id)
        await circle.lucia.client.post(f"/api/transfers/{transfer_id}/approve")

        cancelled, confirmed = await asyncio.gather(
            circle.lucia.client.post(f"/api/transfers/{transfer_id}/cancel"),
            circle.mati.client.post(f"/api/transfers/{transfer_id}/confirm"),
        )

        assert (cancelled.status_code, confirmed.status_code) in {(OK, CONFLICT), (CONFLICT, OK)}
        item = (await circle.lucia.client.get(f"/api/items/{item_id}")).json()
        if confirmed.status_code == OK:
            assert (item["state"], item["holder"]["username"]) == ("lent", "mati")
        else:
            assert (item["state"], item["holder"]["username"]) == ("available", "lucia")


async def test_request_and_delete_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await create_item(circle.lucia, f"Catán {round_number}", circle.group_id)

        requested, deleted = await asyncio.gather(
            circle.mati.client.post(f"/api/items/{item_id}/transfers"),
            circle.lucia.client.delete(f"/api/items/{item_id}"),
        )

        assert (requested.status_code, deleted.status_code) in {
            (CREATED, CONFLICT),
            (NOT_FOUND, NO_CONTENT),
        }
    async with engine.connect() as connection:
        orphans = await connection.scalar(
            text(
                "SELECT count(*) FROM transfers JOIN items ON items.id = transfers.item_id "
                "WHERE items.deleted_at IS NOT NULL"
            )
        )
    assert orphans == 0


async def test_request_and_leave_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    """mati sale del grupo mientras ana pide uno de sus objetos."""
    for round_number in range(RACE_ROUNDS):
        item_id = await create_item(circle.mati, f"Catán {round_number}", circle.group_id)

        requested, left = await asyncio.gather(
            circle.ana.client.post(f"/api/items/{item_id}/transfers"),
            circle.mati.client.post(f"/api/groups/{circle.group_id}/leave"),
        )

        assert (requested.status_code, left.status_code) in {
            (CREATED, CONFLICT),
            (NOT_FOUND, NO_CONTENT),
        }
        item = (await circle.mati.client.get(f"/api/items/{item_id}")).json()
        if left.status_code == NO_CONTENT:
            assert (item["group"], item["state"]) == (None, "available")
            await join(engine, circle.group_id, circle.mati)
        else:
            assert item["state"] == "in_transfer"
            await circle.ana.client.post(f"/api/transfers/{requested.json()['id']}/cancel")
