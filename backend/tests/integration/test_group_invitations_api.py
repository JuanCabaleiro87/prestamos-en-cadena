"""API del administrador: buscar a quién invitar, invitar y cancelar invitaciones (RN-06)."""

from uuid import UUID, uuid7

import pytest
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Person, SignUp, create_group, invite, join


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def candidates(admin: Person, group_id: UUID, text: str) -> list[str]:
    response = await admin.client.get(f"/api/groups/{group_id}/candidates", params={"q": text})
    assert response.status_code == status.HTTP_200_OK, response.text
    return [user["username"] for user in response.json()]


async def test_search_candidates(
    engine: AsyncEngine, mati: Person, lucia: Person, sign_up: SignUp
) -> None:
    workshop = await create_group(mati)
    for name in ("lucas", "luciana", "pedro"):
        await sign_up(name)
    await join(engine, workshop, lucia)
    await invite(mati, workshop, "luciana")

    assert await candidates(mati, workshop, "LUC") == ["lucas"]


async def test_candidates_only_show_id_and_username(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.get(f"/api/groups/{workshop}/candidates", params={"q": "lu"})

    assert response.json() == [{"id": str(lucia.id), "username": "lucia"}]


async def test_search_text_too_short(mati: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.get(f"/api/groups/{workshop}/candidates", params={"q": "l"})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_invite_and_list_pending(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.post(
        f"/api/groups/{workshop}/invitations", json={"username": "Lucia"}
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["status"] == "pending"
    pending = (await mati.client.get(f"/api/groups/{workshop}/invitations")).json()
    assert [(p["id"], p["invitee_username"]) for p in pending] == [(response.json()["id"], "lucia")]
    assert len((await lucia.client.get("/api/invitations")).json()) == 1


async def test_invite_unknown_user(mati: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.post(
        f"/api/groups/{workshop}/invitations", json={"username": "nadie"}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


async def test_invite_a_member(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    await join(engine, workshop, lucia)

    response = await mati.client.post(
        f"/api/groups/{workshop}/invitations", json={"username": "lucia"}
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "Ya es miembro del grupo."}


async def test_invite_twice(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    await invite(mati, workshop, "lucia")

    response = await mati.client.post(
        f"/api/groups/{workshop}/invitations", json={"username": "lucia"}
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "Ya tiene una invitación pendiente a este grupo."}


async def test_cancel_invitation(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    invitation = await invite(mati, workshop, "lucia")

    response = await mati.client.delete(f"/api/groups/{workshop}/invitations/{invitation}")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert (await mati.client.get(f"/api/groups/{workshop}/invitations")).json() == []
    assert (await lucia.client.get("/api/invitations")).json() == []


async def test_cancel_twice(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    invitation = await invite(mati, workshop, "lucia")
    await mati.client.delete(f"/api/groups/{workshop}/invitations/{invitation}")

    response = await mati.client.delete(f"/api/groups/{workshop}/invitations/{invitation}")

    assert response.status_code == status.HTTP_409_CONFLICT


async def test_cancel_unknown_invitation(mati: Person) -> None:
    workshop = await create_group(mati)

    response = await mati.client.delete(f"/api/groups/{workshop}/invitations/{uuid7()}")

    assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "candidates?q=lu"),
        ("POST", "invitations"),
        ("GET", "invitations"),
        ("DELETE", f"invitations/{uuid7()}"),
    ],
)
async def test_common_member_cannot_manage_invitations(
    engine: AsyncEngine, mati: Person, lucia: Person, method: str, path: str
) -> None:
    workshop = await create_group(mati)
    await join(engine, workshop, lucia)

    response = await lucia.client.request(
        method, f"/api/groups/{workshop}/{path}", json={"username": "mati"}
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


async def test_outsider_cannot_invite(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    response = await lucia.client.post(
        f"/api/groups/{workshop}/invitations", json={"username": "lucia"}
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
