"""Reclamos y devoluciones simultáneos: los ordena el lock del objeto (ver ADR 0006).

En cada carrera puede ganar cualquiera de las dos operaciones: las dos salidas tienen
que dejar el objeto en un estado válido.
"""

import asyncio
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Circle, Person, create_item, lend, request_item

RACE_ROUNDS = 5
CREATED, OK, CONFLICT = status.HTTP_201_CREATED, status.HTTP_200_OK, status.HTTP_409_CONFLICT


async def lent_to_mati(circle: Circle, engine: AsyncEngine, round_number: int) -> UUID:
    item_id = await create_item(circle.lucia, f"Taladro {round_number}", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    return item_id


async def item_of(person: Person, item_id: UUID) -> dict[str, object]:
    return (await person.client.get(f"/api/items/{item_id}")).json()


async def test_reclaim_and_confirm_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await lent_to_mati(circle, engine, round_number)
        transfer_id = await request_item(circle.ana, item_id)
        for approver in (circle.mati, circle.lucia):
            await approver.client.post(f"/api/transfers/{transfer_id}/approve")

        reclaimed, confirmed = await asyncio.gather(
            circle.lucia.client.post(f"/api/items/{item_id}/reclaim"),
            circle.ana.client.post(f"/api/transfers/{transfer_id}/confirm"),
        )

        assert reclaimed.status_code == OK
        assert confirmed.status_code in {OK, CONFLICT}
        item = await item_of(circle.lucia, item_id)
        holder = circle.ana if confirmed.status_code == OK else circle.mati
        assert (item["state"], item["reclaimed"]) == ("lent", True)
        assert item["holder"] == {"id": str(holder.id), "username": holder.username}


async def test_reclaim_and_return_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await lent_to_mati(circle, engine, round_number)

        reclaimed, returned = await asyncio.gather(
            circle.lucia.client.post(f"/api/items/{item_id}/reclaim"),
            circle.mati.client.post(f"/api/items/{item_id}/return"),
        )

        assert returned.status_code == CREATED
        assert reclaimed.status_code in {OK, CONFLICT}
        item = await item_of(circle.lucia, item_id)
        assert item["state"] == "in_transfer"
        assert item["reclaimed"] is (reclaimed.status_code == OK)


async def test_two_returns_at_the_same_time(circle: Circle, engine: AsyncEngine) -> None:
    for round_number in range(RACE_ROUNDS):
        item_id = await lent_to_mati(circle, engine, round_number)

        responses = await asyncio.gather(
            circle.mati.client.post(f"/api/items/{item_id}/return"),
            circle.mati.client.post(f"/api/items/{item_id}/return"),
        )

        assert sorted(r.status_code for r in responses) == [CREATED, CONFLICT]
