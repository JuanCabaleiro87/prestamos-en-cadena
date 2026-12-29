"""API del reclamo (RN-24, RN-24a, S-16)."""

from uuid import UUID

from fastapi import status
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Circle, Person, create_item, lend, request_item


async def reclaim(person: Person, item_id: UUID) -> Response:
    return await person.client.post(f"/api/items/{item_id}/reclaim")


async def lent_to_mati(circle: Circle, engine: AsyncEngine) -> UUID:
    item_id = await create_item(circle.lucia, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    return item_id


async def test_reclaim_a_lent_item(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await lent_to_mati(circle, engine)

    response = await reclaim(circle.lucia, item_id)

    assert response.status_code == status.HTTP_200_OK, response.text
    body = response.json()
    assert (body["reclaimed"], body["state"], body["holder"]["username"]) == (True, "lent", "mati")
    assert body["actions"] == []
    seen_by_mati = (await circle.mati.client.get(f"/api/items/{item_id}")).json()
    assert (seen_by_mati["reclaimed"], seen_by_mati["actions"]) == (True, ["return"])


async def test_reclaim_cancels_the_request_in_progress(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await lent_to_mati(circle, engine)
    transfer_id = await request_item(circle.ana, item_id)

    await reclaim(circle.lucia, item_id)

    cancelled = (await circle.ana.client.get(f"/api/transfers/{transfer_id}")).json()
    assert cancelled["status"] == "cancelled"
    assert (await circle.ana.client.get("/api/transfers")).json() == []
    retry = await circle.ana.client.post(f"/api/items/{item_id}/transfers")
    assert retry.status_code == status.HTTP_409_CONFLICT
    assert "reclamó" in retry.json()["detail"]


async def test_only_the_owner_reclaims(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.mati, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.mati, circle.ana)

    for person in (circle.ana, circle.lucia):
        response = await reclaim(person, item_id)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    assert (await circle.mati.client.get(f"/api/items/{item_id}")).json()["reclaimed"] is False


async def test_reclaim_conflicts(circle: Circle, engine: AsyncEngine) -> None:
    available = await create_item(circle.lucia, "Catán", circle.group_id)
    item_id = await lent_to_mati(circle, engine)

    with_owner = await reclaim(circle.lucia, available)
    await reclaim(circle.lucia, item_id)
    twice = await reclaim(circle.lucia, item_id)
    await circle.mati.client.post(f"/api/items/{item_id}/return")
    returning = await reclaim(circle.lucia, item_id)

    assert [r.status_code for r in (with_owner, twice, returning)] == [409, 409, 409]
    assert "ya lo tenés" in with_owner.json()["detail"]
    assert "Ya lo reclamaste" in twice.json()["detail"]
    assert "volviendo" in returning.json()["detail"]
