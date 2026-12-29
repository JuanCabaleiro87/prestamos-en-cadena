"""API de la devolución (RN-25, RN-26) y el ciclo completo de un préstamo."""

from uuid import UUID

from fastapi import status
from httpx import Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord
from tests.integration.people import Circle, Person, SignUp, create_item, lend, request_item


async def give_back(person: Person, item_id: UUID) -> Response:
    return await person.client.post(f"/api/items/{item_id}/return")


async def item_of(person: Person, item_id: UUID) -> dict[str, object]:
    response = await person.client.get(f"/api/items/{item_id}")
    assert response.status_code == status.HTTP_200_OK, response.text
    return response.json()


async def test_return_goes_to_the_owner(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    await lend(engine, item_id, circle.mati, circle.ana)

    response = await give_back(circle.ana, item_id)

    assert response.status_code == status.HTTP_201_CREATED, response.text
    body = response.json()
    assert (body["kind"], body["status"]) == ("return", "approved")
    assert (body["requester"]["username"], body["holder"]["username"]) == ("lucia", "ana")
    assert body["actions"] == ["cancel"]
    seen = await item_of(circle.lucia, item_id)
    assert (seen["state"], seen["holder"]) == ("in_transfer", body["holder"])
    [incoming] = (await circle.lucia.client.get("/api/transfers")).json()
    assert incoming["actions"] == ["confirm", "cancel"]
    assert (await circle.mati.client.get("/api/transfers")).json() == []


async def test_return_cancels_the_request_in_progress(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    request_id = await request_item(circle.ana, item_id)

    response = await give_back(circle.mati, item_id)

    assert response.status_code == status.HTTP_201_CREATED
    cancelled = (await circle.ana.client.get(f"/api/transfers/{request_id}")).json()
    assert cancelled["status"] == "cancelled"


async def test_who_can_return(circle: Circle, engine: AsyncEngine, sign_up: SignUp) -> None:
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)

    other, owner = await give_back(circle.ana, item_id), await give_back(circle.lucia, item_id)
    outsider = await give_back(await sign_up("pedro"), item_id)

    assert [r.status_code for r in (other, owner, outsider)] == [403, 403, 404]
    assert "Solo quien tiene el objeto" in other.json()["detail"]


async def test_return_conflicts(circle: Circle, engine: AsyncEngine) -> None:
    available = await create_item(circle.lucia, "Catán", circle.group_id)
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)

    with_owner = await give_back(circle.lucia, available)
    await give_back(circle.mati, item_id)
    twice = await give_back(circle.mati, item_id)

    assert [r.status_code for r in (with_owner, twice)] == [409, 409]
    assert "volviendo" in twice.json()["detail"]


async def test_the_whole_cycle(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    loan = await request_item(circle.mati, item_id)
    await circle.lucia.client.post(f"/api/transfers/{loan}/approve")
    await circle.mati.client.post(f"/api/transfers/{loan}/confirm")

    await circle.lucia.client.post(f"/api/items/{item_id}/reclaim")
    first = (await give_back(circle.mati, item_id)).json()
    await circle.mati.client.post(f"/api/transfers/{first['id']}/cancel")
    after_cancel = await item_of(circle.lucia, item_id)
    assert (after_cancel["state"], after_cancel["reclaimed"]) == ("lent", True)

    second = (await give_back(circle.mati, item_id)).json()
    confirmed = await circle.lucia.client.post(f"/api/transfers/{second['id']}/confirm")
    assert confirmed.json()["status"] == "completed"
    back = await item_of(circle.lucia, item_id)
    assert (back["state"], back["reclaimed"]) == ("available", False)
    assert back["holder"] == back["owner"]

    deleted = await circle.lucia.client.delete(f"/api/items/{item_id}")
    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    async with AsyncSession(engine) as session:
        events = await session.scalar(
            select(func.count())
            .select_from(CustodyEventRecord)
            .where(CustodyEventRecord.item_id == item_id)
        )
    assert events == 2
