"""API para quitar a un miembro y salir de un grupo (RN-07, RN-08, RN-08a, S-04)."""

from uuid import UUID, uuid7

import pytest
from fastapi import FastAPI, status
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.adapters.http.dependencies import get_items_in_play
from tests.fakes import FakeItemsInPlay
from tests.integration.people import Person, SignUp, create_group, create_item, join

ADMIN_CANNOT_LEAVE = (
    "El administrador no puede dejar su grupo: sin vos, ¿quién invita a los demás? "
    "(Por ahora no se puede pasar la administración a otro.)"
)
ITEMS_IN_PLAY = (
    "Primero hay que devolver todo: no se puede dejar el grupo con objetos de otros "
    "en tu poder, con objetos propios prestados ni con un pedido en curso."
)


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


@pytest.fixture
def items_in_play(app: FastAPI) -> FakeItemsInPlay:
    """Reemplaza la consulta real, para probar la regla sin armar un préstamo entero."""
    fake = FakeItemsInPlay()
    app.dependency_overrides[get_items_in_play] = lambda: fake
    return fake


async def is_member(person: Person, group_id: UUID) -> bool:
    response = await person.client.get(f"/api/groups/{group_id}")
    return response.status_code == status.HTTP_200_OK


async def test_admin_removes_a_member(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    await join(engine, workshop, lucia)

    response = await mati.client.delete(f"/api/groups/{workshop}/members/{lucia.id}")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not await is_member(lucia, workshop)
    assert (await lucia.client.get("/api/groups")).json() == []


async def test_admin_cannot_remove_themselves(mati: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.delete(f"/api/groups/{workshop}/members/{mati.id}")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": ADMIN_CANNOT_LEAVE}
    assert await is_member(mati, workshop)


async def test_remove_someone_who_is_not_a_member(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    for user_id in (lucia.id, uuid7()):
        response = await mati.client.delete(f"/api/groups/{workshop}/members/{user_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_common_member_cannot_remove_others(
    engine: AsyncEngine, mati: Person, lucia: Person, sign_up: SignUp
) -> None:
    workshop = await create_group(mati)
    ana = await sign_up("ana")
    await join(engine, workshop, lucia)
    await join(engine, workshop, ana)

    response = await lucia.client.delete(f"/api/groups/{workshop}/members/{ana.id}")

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert await is_member(ana, workshop)


async def test_member_leaves(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    await join(engine, workshop, lucia)

    response = await lucia.client.post(f"/api/groups/{workshop}/leave")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert not await is_member(lucia, workshop)


async def test_admin_cannot_leave(mati: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.post(f"/api/groups/{workshop}/leave")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": ADMIN_CANNOT_LEAVE}


async def test_outsider_cannot_leave(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    response = await lucia.client.post(f"/api/groups/{workshop}/leave")

    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_items_in_play_block_leaving_and_removal(
    engine: AsyncEngine, mati: Person, lucia: Person, items_in_play: FakeItemsInPlay
) -> None:
    workshop = await create_group(mati)
    await join(engine, workshop, lucia)
    items_in_play.in_play.add((workshop, lucia.id))

    removed = await mati.client.delete(f"/api/groups/{workshop}/members/{lucia.id}")
    left = await lucia.client.post(f"/api/groups/{workshop}/leave")

    for response in (removed, left):
        assert response.status_code == status.HTTP_409_CONFLICT
        assert response.json() == {"detail": ITEMS_IN_PLAY}
    assert await is_member(lucia, workshop)


async def test_leaving_leaves_own_items_of_that_group_without_group(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    other = await create_group(lucia, "Otro")
    await join(engine, workshop, lucia)
    saw = await create_item(lucia, "Sierra", workshop)
    book = await create_item(lucia, "Rayuela", other)
    await create_item(mati, "Martillo", workshop)

    response = await lucia.client.post(f"/api/groups/{workshop}/leave")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert (await lucia.client.get(f"/api/items/{saw}")).json()["group"] is None
    assert (await lucia.client.get(f"/api/items/{book}")).json()["group"]["name"] == "Otro"
    group_items = (await mati.client.get(f"/api/groups/{workshop}/items")).json()
    assert [item["name"] for item in group_items] == ["Martillo"]


async def test_removed_member_items_stay_without_group(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    saw = await create_item(lucia, "Sierra", workshop)

    response = await mati.client.delete(f"/api/groups/{workshop}/members/{lucia.id}")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    detail = (await lucia.client.get(f"/api/items/{saw}")).json()
    assert (detail["group"], detail["owner"]["username"]) == (None, "lucia")
    assert (await mati.client.get(f"/api/groups/{workshop}/items")).json() == []


async def test_items_stay_in_the_group_if_the_member_cannot_leave(
    mati: Person, lucia: Person, engine: AsyncEngine, items_in_play: FakeItemsInPlay
) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    saw = await create_item(lucia, "Sierra", workshop)
    items_in_play.in_play.add((workshop, lucia.id))

    response = await lucia.client.post(f"/api/groups/{workshop}/leave")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert (await lucia.client.get(f"/api/items/{saw}")).json()["group"]["name"] == "Taller"
