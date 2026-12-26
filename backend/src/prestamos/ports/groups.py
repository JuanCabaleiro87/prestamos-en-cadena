"""Puertos de los grupos, sus membresías y los objetos en juego (RN-08)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from prestamos.domain.groups import Group, Membership


@dataclass(frozen=True)
class GroupSummary:
    """Un grupo en el listado de un usuario: si lo administra y cuántos miembros tiene."""

    group: Group
    is_admin: bool
    member_count: int


@dataclass(frozen=True)
class MemberView:
    """Un miembro tal como se muestra en el detalle del grupo."""

    user_id: UUID
    username: str
    joined_at: datetime


class GroupRepository(Protocol):
    async def add(self, group: Group) -> None: ...

    async def update(self, group: Group) -> None: ...

    async def get(self, group_id: UUID) -> Group | None: ...

    async def list_for_member(self, user_id: UUID) -> list[GroupSummary]:
        """Los grupos de los que el usuario es miembro, ordenados por nombre."""
        ...

    async def get_membership(self, group_id: UUID, user_id: UUID) -> Membership | None: ...

    async def list_members(self, group_id: UUID) -> list[MemberView]:
        """Los miembros del grupo, por orden de llegada."""
        ...

    async def add_member(self, membership: Membership) -> None: ...

    async def remove_member(self, group_id: UUID, user_id: UUID) -> None: ...


class ItemsInPlay(Protocol):
    """Si un miembro tiene objetos en juego dentro de un grupo (RN-08).

    En juego: objetos de otros en su poder, u objetos propios prestados a otro.
    """

    async def has_items_in_play(self, group_id: UUID, user_id: UUID) -> bool: ...
