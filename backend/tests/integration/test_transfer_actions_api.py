"""API de pedidos: aprobar, rechazar, confirmar la entrega y cancelar (RN-19 a RN-23a)."""

from uuid import UUID

from fastapi import status
from httpx import Response

from tests.integration.people import Circle, Person, create_item, request_item


async def act(person: Person, transfer_id: UUID, action: str) -> Response:
    return await person.client.post(f"/api/transfers/{transfer_id}/{action}")


async def item_of(person: Person, item_id: UUID) -> dict[str, object]:
    response = await person.client.get(f"/api/items/{item_id}")
    assert response.status_code == status.HTTP_200_OK, response.text
    return response.json()


async def test_a_full_loan(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    transfer_id = await request_item(circle.mati, item_id)

    approved = await act(circle.lucia, transfer_id, "approve")
    assert approved.status_code == status.HTTP_200_OK
    assert approved.json()["status"] == "approved"
    assert (await item_of(circle.mati, item_id))["state"] == "in_transfer"

    completed = await act(circle.mati, transfer_id, "confirm")
    assert completed.status_code == status.HTTP_200_OK
    assert completed.json()["status"] == "completed"
    assert completed.json()["actions"] == []
    assert (await item_of(circle.lucia, item_id))["state"] == "lent"
    assert (await circle.mati.client.get("/api/transfers")).json() == []


async def test_a_chain_transfer_with_consultar(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    first = await request_item(circle.mati, item_id)
    await act(circle.lucia, first, "approve")
    await act(circle.mati, first, "confirm")

    second = await request_item(circle.ana, item_id)
    halfway = await act(circle.lucia, second, "approve")
    assert halfway.json()["status"] == "pending"
    assert (halfway.json()["owner_approved"], halfway.json()["holder_approved"]) == (True, False)
    approved = await act(circle.mati, second, "approve")
    assert approved.json()["status"] == "approved"
    completed = await act(circle.ana, second, "confirm")

    assert completed.json()["status"] == "completed"
    assert (await item_of(circle.lucia, item_id))["state"] == "lent"


async def test_reject_and_cancel_return_the_item(circle: Circle) -> None:
    rejected_item = await create_item(circle.lucia, "Catán", circle.group_id)
    cancelled_item = await create_item(circle.lucia, "Dixit", circle.group_id)
    rejected = await request_item(circle.mati, rejected_item)
    cancelled = await request_item(circle.mati, cancelled_item)
    await act(circle.lucia, cancelled, "approve")

    assert (await act(circle.lucia, rejected, "reject")).json()["status"] == "rejected"
    assert (await act(circle.mati, cancelled, "cancel")).json()["status"] == "cancelled"

    for item_id in (rejected_item, cancelled_item):
        assert (await item_of(circle.lucia, item_id))["state"] == "available"


async def test_actions_that_are_not_yours(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    transfer_id = await request_item(circle.mati, item_id)

    for person, action in ((circle.mati, "approve"), (circle.mati, "reject")):
        response = await act(person, transfer_id, action)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "no te corresponde" in response.json()["detail"]
    await act(circle.lucia, transfer_id, "approve")
    assert (await act(circle.lucia, transfer_id, "confirm")).status_code == (
        status.HTTP_403_FORBIDDEN
    )


async def test_actions_at_the_wrong_time(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    transfer_id = await request_item(circle.mati, item_id)

    early = await act(circle.mati, transfer_id, "confirm")
    assert early.status_code == status.HTTP_409_CONFLICT
    assert "faltan aprobaciones" in early.json()["detail"]
    await act(circle.lucia, transfer_id, "approve")
    twice = await act(circle.lucia, transfer_id, "approve")
    assert twice.status_code == status.HTTP_409_CONFLICT
    await act(circle.mati, transfer_id, "cancel")
    for person, action in ((circle.mati, "cancel"), (circle.mati, "confirm")):
        assert (await act(person, transfer_id, action)).status_code == status.HTTP_409_CONFLICT
