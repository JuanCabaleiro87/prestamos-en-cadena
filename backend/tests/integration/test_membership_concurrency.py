"""Pedidos simultáneos sobre la misma invitación: decide PostgreSQL, no Python.

- Dos invitaciones a la vez: el índice único parcial deja pasar una sola.
- Aceptar y cancelar a la vez: `SELECT ... FOR UPDATE` ordena los dos pedidos, y el
  segundo encuentra la invitación ya resuelta.
"""

import asyncio

import pytest
from fastapi import status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Person, SignUp, create_group, invite

# Cuántas veces se repite la carrera de aceptar y cancelar: en cada vuelta puede ganar
# cualquiera de los dos, y las dos salidas tienen que dejar un estado válido.
RACE_ROUNDS = 5


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def test_simultaneous_invitations(engine: AsyncEngine, mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    responses = await asyncio.gather(
        *(
            mati.client.post(f"/api/groups/{workshop}/invitations", json={"username": "lucia"})
            for _ in range(2)
        )
    )

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT]
    async with engine.connect() as connection:
        count = await connection.scalar(
            text("SELECT count(*) FROM invitations WHERE invitee_id = :id AND status = 'pending'"),
            {"id": lucia.id},
        )
    assert count == 1


async def test_accept_and_cancel_at_the_same_time(mati: Person, lucia: Person) -> None:
    workshop = await create_group(mati)

    for _ in range(RACE_ROUNDS):
        invitation = await invite(mati, workshop, "lucia")

        accepted, cancelled = await asyncio.gather(
            lucia.client.post(f"/api/invitations/{invitation}/accept"),
            mati.client.delete(f"/api/groups/{workshop}/invitations/{invitation}"),
        )

        accept_won = accepted.status_code == status.HTTP_200_OK
        assert (accepted.status_code, cancelled.status_code) in {
            (status.HTTP_200_OK, status.HTTP_409_CONFLICT),
            (status.HTTP_409_CONFLICT, status.HTTP_204_NO_CONTENT),
        }
        detail = await lucia.client.get(f"/api/groups/{workshop}")
        assert (detail.status_code == status.HTTP_200_OK) is accept_won
        if accept_won:
            # Para la próxima vuelta, lucia vuelve a quedar afuera.
            removed = await mati.client.delete(f"/api/groups/{workshop}/members/{lucia.id}")
            assert removed.status_code == status.HTTP_204_NO_CONTENT
