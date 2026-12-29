"""API de pedidos: pedir un objeto (RN-17 a RN-19a, S-09)."""

from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Person, SignUp, create_group, create_item, join, lend


@dataclass(frozen=True)
class Circle:
    group_id: UUID
    lucia: Person
    mati: Person
    ana: Person


@pytest.fixture
async def circle(sign_up: SignUp, engine: AsyncEngine) -> Circle:
    lucia, mati, ana = [await sign_up(name) for name in ("lucia", "mati", "ana")]
    group_id = await create_group(lucia, "Juegos")
    for member in (mati, ana):
        await join(engine, group_id, member)
    return Circle(group_id, lucia, mati, ana)


async def test_request_an_available_item(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)

    response = await circle.mati.client.post(f"/api/items/{item_id}/transfers")

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["status"] == "pending"
    assert body["item"] == {"id": str(item_id), "name": "Catán"}
    assert body["requester"] == {"id": str(circle.mati.id), "username": "mati"}
    assert body["holder"]["username"] == body["owner"]["username"] == "lucia"
    assert body["needs_owner_approval"] is False
    assert (body["holder_approved"], body["owner_approved"]) == (False, False)
    assert body["actions"] == ["cancel"]
    item = await circle.mati.client.get(f"/api/items/{item_id}")
    assert item.json()["state"] == "in_transfer"


async def test_request_in_chain(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)

    response = await circle.ana.client.post(f"/api/items/{item_id}/transfers")

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["holder"]["username"] == "mati"
    assert body["owner"]["username"] == "lucia"
    assert body["needs_owner_approval"] is True


async def test_items_that_cannot_be_requested(circle: Circle, engine: AsyncEngine) -> None:
    own = await create_item(circle.lucia, "Propio", circle.group_id)
    held = await create_item(circle.lucia, "Prestado", circle.group_id)
    await lend(engine, held, circle.lucia, circle.mati)
    requested = await create_item(circle.lucia, "Pedido", circle.group_id)
    await circle.ana.client.post(f"/api/items/{requested}/transfers")

    for person, item_id, message in (
        (circle.lucia, own, "ya es tuyo"),
        (circle.mati, held, "ya lo tenés"),
        (circle.mati, requested, "Llegaste tarde"),
    ):
        response = await person.client.post(f"/api/items/{item_id}/transfers")
        assert response.status_code == status.HTTP_409_CONFLICT
        assert message in response.json()["detail"]


async def test_only_members_can_request(circle: Circle, sign_up: SignUp) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    without_group = await create_item(circle.lucia, "Sin grupo")
    stranger = await sign_up("extranjero")

    for person, target in (
        (stranger, item_id),
        (circle.mati, without_group),
        (circle.mati, uuid4()),
    ):
        response = await person.client.post(f"/api/items/{target}/transfers")
        assert response.status_code == status.HTTP_404_NOT_FOUND
