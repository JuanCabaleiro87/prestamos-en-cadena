"""API de objetos: editar, cambiar de grupo y eliminar, solo el dueño (RN-05, RN-09 a RN-11)."""

import pytest
from fastapi import status
from httpx import Response
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.domain.items import ItemState
from tests.integration.people import (
    Person,
    SignUp,
    create_group,
    create_item,
    join,
    set_state,
)


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def put_group(person: Person, item_id: object, group_id: object | None) -> Response:
    return await person.client.put(
        f"/api/items/{item_id}/group",
        json={"group_id": str(group_id) if group_id else None},
    )


async def test_owner_edits_only_the_sent_fields(lucia: Person) -> None:
    item_id = await create_item(lucia, "Taladro")

    response = await lucia.client.patch(
        f"/api/items/{item_id}",
        json={"name": " Taladro inalámbrico ", "requires_approval": False},
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["name"] == "Taladro inalámbrico"
    assert body["requires_approval"] is False
    assert body["category"]["slug"] == "herramientas"


async def test_empty_description_clears_it(lucia: Person) -> None:
    item_id = await create_item(lucia, "Taladro")
    await lucia.client.patch(f"/api/items/{item_id}", json={"description": "Con mecha"})

    response = await lucia.client.patch(f"/api/items/{item_id}", json={"description": ""})

    assert response.json()["description"] is None


async def test_invalid_edit_leaves_the_item_as_it_was(lucia: Person) -> None:
    item_id = await create_item(lucia, "Taladro")

    for body in ({"name": "a"}, {"category": "naves"}, {"image_url": "ftp://x.com/a"}):
        response = await lucia.client.patch(f"/api/items/{item_id}", json=body)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    assert (await lucia.client.get(f"/api/items/{item_id}")).json()["name"] == "Taladro"


async def test_put_move_and_remove_from_groups(lucia: Person) -> None:
    workshop = await create_group(lucia, "Taller")
    library = await create_group(lucia, "Biblioteca")
    item_id = await create_item(lucia, "Taladro")

    response = await put_group(lucia, item_id, workshop)
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["group"]["name"] == "Taller"

    await put_group(lucia, item_id, library)
    assert (await lucia.client.get(f"/api/groups/{workshop}/items")).json() == []
    assert len((await lucia.client.get(f"/api/groups/{library}/items")).json()) == 1

    response = await put_group(lucia, item_id, None)
    assert response.json()["group"] is None
    assert (await lucia.client.get(f"/api/groups/{library}/items")).json() == []


async def test_group_of_others_is_not_found(mati: Person, lucia: Person) -> None:
    foreign = await create_group(mati, "De mati")
    item_id = await create_item(lucia, "Taladro")

    response = await put_group(lucia, item_id, foreign)

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert (await lucia.client.get(f"/api/items/{item_id}")).json()["group"] is None


async def test_owner_deletes_an_available_item(lucia: Person) -> None:
    workshop = await create_group(lucia, "Taller")
    item_id = await create_item(lucia, "Taladro", workshop)

    response = await lucia.client.delete(f"/api/items/{item_id}")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert (await lucia.client.get(f"/api/items/{item_id}")).status_code == 404
    assert (await lucia.client.get("/api/items")).json() == []
    assert (await lucia.client.get(f"/api/groups/{workshop}/items")).json() == []


async def test_item_away_from_its_owner_cannot_move_nor_be_deleted(
    lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(lucia, "Taller")
    library = await create_group(lucia, "Biblioteca")
    item_id = await create_item(lucia, "Taladro", workshop)
    await set_state(engine, item_id, ItemState.LENT)

    for response in (
        await put_group(lucia, item_id, library),
        await put_group(lucia, item_id, None),
        await lucia.client.delete(f"/api/items/{item_id}"),
    ):
        assert response.status_code == status.HTTP_409_CONFLICT
        assert response.json() == {"detail": "Primero el objeto tiene que volver a tus manos."}

    detail = (await lucia.client.get(f"/api/items/{item_id}")).json()
    assert detail["group"]["name"] == "Taller"

    edited = await lucia.client.patch(f"/api/items/{item_id}", json={"name": "Taladro viajero"})
    assert edited.status_code == status.HTTP_200_OK


async def test_members_and_the_admin_cannot_touch_items_of_others(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    """mati administra el grupo; el objeto es de lucia."""
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    item_id = await create_item(lucia, "Taladro", workshop)

    for response in (
        await mati.client.patch(f"/api/items/{item_id}", json={"name": "Mío"}),
        await put_group(mati, item_id, None),
        await mati.client.delete(f"/api/items/{item_id}"),
    ):
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert response.json() == {"detail": "Solo el dueño del objeto puede hacer eso."}

    detail = (await lucia.client.get(f"/api/items/{item_id}")).json()
    assert (detail["name"], detail["group"]["name"]) == ("Taladro", "Taller")


async def test_outsiders_get_not_found(mati: Person, lucia: Person) -> None:
    item_id = await create_item(lucia, "Taladro")

    for response in (
        await mati.client.patch(f"/api/items/{item_id}", json={"name": "Mío"}),
        await put_group(mati, item_id, None),
        await mati.client.delete(f"/api/items/{item_id}"),
    ):
        assert response.status_code == status.HTTP_404_NOT_FOUND
