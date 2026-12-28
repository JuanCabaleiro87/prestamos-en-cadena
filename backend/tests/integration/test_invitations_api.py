"""API del invitado: ver sus invitaciones, aceptarlas y rechazarlas (RN-06)."""

from uuid import uuid7

import pytest
from fastapi import status

from tests.integration.people import Person, SignUp, create_group, invite


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def test_my_invitations_with_names(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati, "Taller")
    invitation = await invite(mati, workshop, "lucia")

    response = await lucia.client.get("/api/invitations")

    assert response.status_code == status.HTTP_200_OK
    [pending] = response.json()
    assert (pending["id"], pending["group_id"], pending["group_name"]) == (
        str(invitation),
        str(workshop),
        "Taller",
    )
    assert pending["invited_by_username"] == "mati"


async def test_accept(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati, "Taller")
    invitation = await invite(mati, workshop, "lucia")

    response = await lucia.client.post(f"/api/invitations/{invitation}/accept")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == str(workshop)
    assert [g["name"] for g in (await lucia.client.get("/api/groups")).json()] == ["Taller"]
    assert (await lucia.client.get("/api/invitations")).json() == []
    members = (await mati.client.get(f"/api/groups/{workshop}")).json()["members"]
    assert [m["username"] for m in members] == ["mati", "lucia"]


async def test_reject(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati, "Taller")
    invitation = await invite(mati, workshop, "lucia")

    response = await lucia.client.post(f"/api/invitations/{invitation}/reject")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert (await lucia.client.get("/api/groups")).json() == []
    assert (await lucia.client.get("/api/invitations")).json() == []
    # Quien rechazó se puede volver a invitar.
    await invite(mati, workshop, "lucia")


@pytest.mark.parametrize("answer", ["accept", "reject"])
async def test_someone_elses_invitation(
    mati: Person, lucia: Person, sign_up: SignUp, answer: str
) -> None:
    workshop = await create_group(mati)
    invitation = await invite(mati, workshop, "lucia")
    pedro = await sign_up("pedro")

    for person, invitation_id in ((pedro, invitation), (mati, invitation), (lucia, uuid7())):
        response = await person.client.post(f"/api/invitations/{invitation_id}/{answer}")
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert response.json() == {"detail": "Esa invitación no existe."}


async def test_cannot_answer_twice(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    invitation = await invite(mati, workshop, "lucia")
    await lucia.client.post(f"/api/invitations/{invitation}/reject")

    response = await lucia.client.post(f"/api/invitations/{invitation}/accept")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert (await lucia.client.get("/api/groups")).json() == []


async def test_cannot_accept_a_cancelled_invitation(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)
    invitation = await invite(mati, workshop, "lucia")
    await mati.client.delete(f"/api/groups/{workshop}/invitations/{invitation}")

    response = await lucia.client.post(f"/api/invitations/{invitation}/accept")

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "Esa invitación ya fue respondida o cancelada."}
