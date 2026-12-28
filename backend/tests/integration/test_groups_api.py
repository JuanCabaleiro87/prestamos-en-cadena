"""API de grupos: crear, listar, ver y editar (RN-03 a RN-05)."""

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Person, SignUp, create_group, join


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def test_create_group(mati: Person) -> None:
    response = await mati.client.post(
        "/api/groups", json={"name": " Los del taller ", "description": "Herramientas del barrio"}
    )

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["name"] == "Los del taller"
    assert body["description"] == "Herramientas del barrio"
    assert body["admin_id"] == str(mati.id)

    detail = (await mati.client.get(f"/api/groups/{body['id']}")).json()
    assert [member["username"] for member in detail["members"]] == ["mati"]


async def test_blank_description_is_none(mati: Person) -> None:
    response = await mati.client.post("/api/groups", json={"name": "Taller", "description": "  "})

    assert response.json()["description"] is None


async def test_description_is_optional(mati: Person) -> None:
    response = await mati.client.post("/api/groups", json={"name": "Taller"})

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["description"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"name": "ab"},
        {"name": "a" * 51},
        {"name": "     "},
        {"name": "Taller", "description": "a" * 301},
        {"name": "Taller", "extra": True},
        {},
    ],
)
async def test_invalid_group_is_not_created(mati: Person, body: dict[str, object]) -> None:
    response = await mati.client.post("/api/groups", json=body)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert (await mati.client.get("/api/groups")).json() == []


async def test_same_name_twice(mati: Person, lucia: Person) -> None:
    await create_group(mati, "Amigos")
    await create_group(lucia, "Amigos")

    assert len((await mati.client.get("/api/groups")).json()) == 1
    assert len((await lucia.client.get("/api/groups")).json()) == 1


async def test_my_groups_with_role_and_member_count(
    engine: AsyncEngine, mati: Person, lucia: Person, sign_up: SignUp
) -> None:
    workshop = await create_group(mati, "Taller")
    library = await create_group(lucia, "Biblioteca")
    await create_group(await sign_up("pedro"), "Ajeno")
    await join(engine, library, mati)

    response = await mati.client.get("/api/groups")

    assert response.status_code == status.HTTP_200_OK
    assert [(g["id"], g["name"], g["is_admin"], g["member_count"]) for g in response.json()] == [
        (str(library), "Biblioteca", False, 2),
        (str(workshop), "Taller", True, 1),
    ]


async def test_no_groups_yet(mati: Person) -> None:
    assert (await mati.client.get("/api/groups")).json() == []


async def test_group_detail_admin_first(
    engine: AsyncEngine, mati: Person, lucia: Person, sign_up: SignUp
) -> None:
    workshop = await create_group(mati, "Taller", "Herramientas")
    await join(engine, workshop, lucia)
    await join(engine, workshop, await sign_up("ana"))

    response = await lucia.client.get(f"/api/groups/{workshop}")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert (body["name"], body["description"], body["admin_id"]) == (
        "Taller",
        "Herramientas",
        str(mati.id),
    )
    assert [member["username"] for member in body["members"]] == ["mati", "lucia", "ana"]
    assert set(body["members"][0]) == {"id", "username", "joined_at"}


async def test_outsider_does_not_see_the_group(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    response = await lucia.client.get(f"/api/groups/{workshop}")

    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_admin_edits_the_group(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati, "Taller", "Herramientas")
    await join(engine, workshop, lucia)

    response = await mati.client.patch(
        f"/api/groups/{workshop}", json={"name": "Taller del barrio"}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["name"] == "Taller del barrio"
    assert response.json()["description"] == "Herramientas"
    seen_by_lucia = (await lucia.client.get(f"/api/groups/{workshop}")).json()
    assert seen_by_lucia["name"] == "Taller del barrio"


async def test_empty_description_clears_it(mati: Person) -> None:
    workshop = await create_group(mati, "Taller", "Herramientas")

    response = await mati.client.patch(f"/api/groups/{workshop}", json={"description": ""})

    assert response.json()["description"] is None


async def test_invalid_edit_changes_nothing(mati: Person) -> None:
    workshop = await create_group(mati, "Taller")

    response = await mati.client.patch(f"/api/groups/{workshop}", json={"name": "ab"})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert (await mati.client.get(f"/api/groups/{workshop}")).json()["name"] == "Taller"


async def test_common_member_cannot_edit(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati, "Taller")
    await join(engine, workshop, lucia)

    response = await lucia.client.patch(f"/api/groups/{workshop}", json={"name": "Mío"})

    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert (await mati.client.get(f"/api/groups/{workshop}")).json()["name"] == "Taller"
