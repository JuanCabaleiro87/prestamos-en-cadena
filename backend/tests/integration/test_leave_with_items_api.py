"""RN-08 por la API, con la consulta real: salir o ser quitado con objetos en juego."""

from uuid import UUID

from fastapi import status
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Circle, Person, create_item, lend, request_item


async def leave(person: Person, group_id: UUID) -> Response:
    return await person.client.post(f"/api/groups/{group_id}/leave")


async def remove(admin: Person, group_id: UUID, member: Person) -> Response:
    return await admin.client.delete(f"/api/groups/{group_id}/members/{member.id}")


async def test_holding_an_item_of_another(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)

    response = await leave(circle.mati, circle.group_id)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert "un pedido en curso" in response.json()["detail"]
    assert (await remove(circle.lucia, circle.group_id, circle.mati)).status_code == (
        status.HTTP_409_CONFLICT
    )


async def test_own_item_lent_to_another(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.mati, "Catán", circle.group_id)
    await lend(engine, item_id, circle.mati, circle.ana)

    assert (await leave(circle.mati, circle.group_id)).status_code == status.HTTP_409_CONFLICT


async def test_requester_with_a_request_in_progress(circle: Circle) -> None:
    item_id = await create_item(circle.ana, "Catán", circle.group_id)
    await request_item(circle.mati, item_id)

    assert (await leave(circle.mati, circle.group_id)).status_code == status.HTTP_409_CONFLICT
    assert (await remove(circle.lucia, circle.group_id, circle.ana)).status_code == (
        status.HTTP_409_CONFLICT
    )


async def test_after_cancelling_the_request_they_can_leave(circle: Circle) -> None:
    item_id = await create_item(circle.ana, "Catán", circle.group_id)
    transfer_id = await request_item(circle.mati, item_id)
    await circle.mati.client.post(f"/api/transfers/{transfer_id}/cancel")

    assert (await leave(circle.mati, circle.group_id)).status_code == status.HTTP_204_NO_CONTENT
    assert (await remove(circle.lucia, circle.group_id, circle.ana)).status_code == (
        status.HTTP_204_NO_CONTENT
    )
