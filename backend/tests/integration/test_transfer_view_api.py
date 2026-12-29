"""API de pedidos: mis traspasos en curso y quién ve cada pedido."""

from uuid import uuid4

from fastapi import status

from tests.integration.people import Circle, create_item, request_item


async def test_my_transfers_with_the_actions_of_each(circle: Circle) -> None:
    older = await create_item(circle.lucia, "Catán", circle.group_id)
    newer = await create_item(circle.lucia, "Dixit", circle.group_id)
    await request_item(circle.mati, older)
    await request_item(circle.ana, newer)

    owner = (await circle.lucia.client.get("/api/transfers")).json()
    requester = (await circle.mati.client.get("/api/transfers")).json()

    assert [t["item"]["name"] for t in owner] == ["Dixit", "Catán"]
    assert owner[0]["actions"] == ["approve", "reject", "cancel"]
    assert [t["item"]["name"] for t in requester] == ["Catán"]
    assert requester[0]["actions"] == ["cancel"]


async def test_a_participant_gets_the_transfer(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    transfer_id = await request_item(circle.mati, item_id)

    response = await circle.lucia.client.get(f"/api/transfers/{transfer_id}")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["requester"]["username"] == "mati"


async def test_outsiders_and_the_admin_get_404(circle: Circle) -> None:
    """lucia administra el grupo, pero el pedido es entre mati y ana."""
    item_id = await create_item(circle.mati, "Catán", circle.group_id)
    transfer_id = await request_item(circle.ana, item_id)

    for path in (f"/api/transfers/{transfer_id}", f"/api/transfers/{uuid4()}"):
        response = await circle.lucia.client.get(path)
        assert response.status_code == status.HTTP_404_NOT_FOUND
    cancel = await circle.lucia.client.post(f"/api/transfers/{transfer_id}/cancel")
    assert cancel.status_code == status.HTTP_404_NOT_FOUND
