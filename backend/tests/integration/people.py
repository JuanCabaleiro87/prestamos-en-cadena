"""Varios usuarios con sesión en el mismo test, cada uno con su propio cliente.

El fixture `sign_up` (en `conftest.py`) los crea.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid7

from fastapi import status
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.models import CustodyEventRecord, ItemRecord, TransferRecord
from prestamos.domain.groups import Membership
from prestamos.domain.items import ItemState
from prestamos.domain.transfers import TransferStatus


@dataclass(frozen=True)
class Person:
    """Un usuario registrado y su cliente, que guarda la cookie de su sesión."""

    id: UUID
    username: str
    client: AsyncClient


type SignUp = Callable[[str], Awaitable[Person]]


@dataclass(frozen=True)
class Circle:
    """Un grupo de tres (fixture `circle`): lucia lo administra; mati y ana son miembros."""

    group_id: UUID
    lucia: Person
    mati: Person
    ana: Person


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

    Sirve para probar reglas de estado sin recorrer un préstamo entero. Para un préstamo
    con su cadena de custodia, ver `lend`.
    """
    async with AsyncSession(engine) as session, session.begin():
        await session.execute(
            update(ItemRecord).where(ItemRecord.id == item_id).values(state=state)
        )


async def lend(
    engine: AsyncEngine,
    item_id: UUID,
    owner: Person,
    holder: Person,
    at: datetime | None = None,
) -> None:
    """Deja el objeto prestado a `holder` directo en la base, con su pedido completado y su
    evento en la cadena de custodia en `at` (ahora, si no se indica), como si se hubiera
    recorrido el préstamo entero."""
    now = at or datetime.now(UTC)
    transfer_id = uuid7()
    async with AsyncSession(engine) as session, session.begin():
        session.add(
            TransferRecord(
                id=transfer_id,
                item_id=item_id,
                requester_id=holder.id,
                holder_id=owner.id,
                owner_id=owner.id,
                needs_owner_approval=False,
                status=TransferStatus.COMPLETED,
                created_at=now,
                closed_at=now,
                closed_by=holder.id,
            )
        )
        await session.flush()
        session.add(
            CustodyEventRecord(
                id=uuid7(),
                item_id=item_id,
                transfer_id=transfer_id,
                from_user_id=owner.id,
                to_user_id=holder.id,
                occurred_at=now,
            )
        )
        await session.execute(
            update(ItemRecord).where(ItemRecord.id == item_id).values(state=ItemState.LENT)
        )


async def request_item(person: Person, item_id: UUID) -> UUID:
    """Pide el objeto por la API y devuelve el id del pedido."""
    response = await person.client.post(f"/api/items/{item_id}/transfers")
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return UUID(response.json()["id"])
