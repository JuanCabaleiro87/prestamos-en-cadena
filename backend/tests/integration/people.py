"""Varios usuarios con sesión en el mismo test, cada uno con su propio cliente.

El fixture `sign_up` (en `conftest.py`) los crea.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from fastapi import status
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.models import ItemRecord
from prestamos.domain.groups import Membership
from prestamos.domain.items import ItemState


@dataclass(frozen=True)
class Person:
    """Un usuario registrado y su cliente, que guarda la cookie de su sesión."""

    id: UUID
    username: str
    client: AsyncClient


type SignUp = Callable[[str], Awaitable[Person]]


async def join(engine: AsyncEngine, group_id: UUID, person: Person) -> None:
    """Hace miembro a `person` directo en la base, sin pasar por las invitaciones."""
    async with AsyncSession(engine) as session, session.begin():
        await SqlAlchemyGroupRepository(session).add_member(
            Membership(group_id=group_id, user_id=person.id, joined_at=datetime.now(UTC))
        )


async def create_group(
    person: Person, name: str = "Taller", description: str | None = None
) -> UUID:
    """Crea un grupo por la API y devuelve su id."""
    response = await person.client.post(
        "/api/groups", json={"name": name, "description": description}
    )
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return UUID(response.json()["id"])


async def invite(admin: Person, group_id: UUID, username: str) -> UUID:
    """Invita por la API y devuelve el id de la invitación."""
    response = await admin.client.post(
        f"/api/groups/{group_id}/invitations", json={"username": username}
    )
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return UUID(response.json()["id"])


async def create_item(person: Person, name: str = "Taladro", group_id: UUID | None = None) -> UUID:
    """Crea un objeto por la API (en la categoría Herramientas) y devuelve su id."""
    response = await person.client.post(
        "/api/items",
        json={
            "name": name,
            "category": "herramientas",
            "group_id": str(group_id) if group_id else None,
        },
    )
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return UUID(response.json()["id"])


async def set_state(engine: AsyncEngine, item_id: UUID, state: ItemState) -> None:
    """Cambia el estado del objeto directo en la base.

    Hasta que existan los préstamos, es la única forma de tener un objeto que no está en
    poder de su dueño (RN-11).
    """
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(
            update(ItemRecord).where(ItemRecord.id == item_id).values(state=state)
        )
