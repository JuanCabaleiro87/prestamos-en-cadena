"""API de objetos: mis objetos, el detalle y los objetos de un grupo, con quién los ve
(RN-16, S-04 y control de acceso)."""

from uuid import uuid4

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Person, SignUp, create_group, create_item, join


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


@pytest.fixture
async def pablo(sign_up: SignUp) -> Person:
    return await sign_up("pablo")


async def test_my_items_by_name_with_their_group(mati: Person, lucia: Person) -> None:
    workshop = await create_group(lucia, "Taller")
    await create_item(lucia, "Sierra", workshop)
    await create_item(lucia, "Rayuela")
    await create_item(mati, "Martillo")

    response = await lucia.client.get("/api/items")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert [item["name"] for item in body] == ["Rayuela", "Sierra"]
    assert [item["group"] and item["group"]["name"] for item in body] == [None, "Taller"]


async def test_owner_sees_the_detail(lucia: Person) -> None:
    item_id = await create_item(lucia, "Rayuela")

    response = await lucia.client.get(f"/api/items/{item_id}")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["name"] == "Rayuela"


async def test_member_of_the_group_sees_the_detail(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    item_id = await create_item(lucia, "Sierra", workshop)

    response = await mati.client.get(f"/api/items/{item_id}")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["owner"]["username"] == "lucia"


async def test_outsider_and_missing_items_are_not_found(
    mati: Person, lucia: Person, pablo: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    in_group = await create_item(lucia, "Sierra", workshop)
    without_group = await create_item(lucia, "Rayuela")

    for person, item_id in ((pablo, in_group), (mati, without_group), (mati, uuid4())):
        response = await person.client.get(f"/api/items/{item_id}")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert response.json() == {"detail": "Ese objeto no existe (o no lo podés ver)."}


async def test_former_member_no_longer_sees_the_item(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)
    item_id = await create_item(mati, "Martillo", workshop)
    assert (await lucia.client.post(f"/api/groups/{workshop}/leave")).status_code == 204

    response = await lucia.client.get(f"/api/items/{item_id}")

    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_group_items_of_every_member(
    mati: Person, lucia: Person, engine: AsyncEngine
) -> None:
    workshop = await create_group(mati, "Taller")
    other = await create_group(lucia, "Otro")
    await join(engine, workshop, lucia)
    await create_item(lucia, "Sierra", workshop)
    await create_item(mati, "Martillo", workshop)
    await create_item(lucia, "En otro", other)
    await create_item(lucia, "Sin grupo")

    response = await lucia.client.get(f"/api/groups/{workshop}/items")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert [(item["name"], item["owner"]["username"]) for item in body] == [
        ("Martillo", "mati"),
        ("Sierra", "lucia"),
    ]
    assert {item["state"] for item in body} == {"available"}


async def test_group_items_for_outsiders_is_not_found(mati: Person, pablo: Person) -> None:
    workshop = await create_group(mati, "Taller")

    response = await pablo.client.get(f"/api/groups/{workshop}/items")

    assert response.status_code == status.HTTP_404_NOT_FOUND
