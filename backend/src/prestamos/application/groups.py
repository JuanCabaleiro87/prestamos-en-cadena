"""Casos de uso de los grupos: crearlos, listarlos, verlos y editarlos (RN-03 a RN-05)."""

from dataclasses import dataclass, replace
from uuid import UUID, uuid7

from prestamos.domain.groups import (
    Group,
    GroupNotFoundError,
    Membership,
    NotGroupAdminError,
    normalize_group_description,
    normalize_group_name,
)
from prestamos.domain.users import User
from prestamos.ports.clock import Clock
from prestamos.ports.groups import GroupRepository, GroupSummary, MemberView


@dataclass(frozen=True)
class GroupDetail:
    """El grupo con sus miembros: el administrador primero y los demás por llegada."""

    group: Group
    members: list[MemberView]


async def create_group(
    name: str,
    description: str | None,
    creator: User,
    *,
    groups: GroupRepository,
    clock: Clock,
) -> Group:
    """Crea el grupo con `creator` como administrador y como su primer miembro."""
    now = clock.now()
    group = Group(
        id=uuid7(),
        name=normalize_group_name(name),
        description=normalize_group_description(description),
        admin_id=creator.id,
        created_at=now,
    )
    await groups.add(group)
    await groups.add_member(Membership(group_id=group.id, user_id=creator.id, joined_at=now))
    return group


async def list_my_groups(user: User, *, groups: GroupRepository) -> list[GroupSummary]:
    """Los grupos de los que `user` es miembro, por nombre, con su rol en cada uno."""
    return await groups.list_for_member(user.id)


async def get_member_group(group_id: UUID, user: User, *, groups: GroupRepository) -> Group:
    """Devuelve el grupo si `user` es miembro.

    Si no lo es, lanza `GroupNotFoundError`, el mismo error que para un grupo inexistente:
    así no se revela qué grupos existen (ver ADR 0005).
    """
    group = await groups.get(group_id)
    if group is None or await groups.get_membership(group_id, user.id) is None:
        raise GroupNotFoundError
    return group


async def get_admin_group(group_id: UUID, user: User, *, groups: GroupRepository) -> Group:
    """Devuelve el grupo si `user` lo administra.

    Quien no es miembro recibe `GroupNotFoundError`; el miembro común, que ya sabe que el
    grupo existe, `NotGroupAdminError`.
    """
    group = await get_member_group(group_id, user, groups=groups)
    if group.admin_id != user.id:
        raise NotGroupAdminError
    return group


async def get_group_detail(group: Group, *, groups: GroupRepository) -> GroupDetail:
    """El detalle de un grupo que el usuario ya puede ver (ver `get_member_group`)."""
    members = await groups.list_members(group.id)
    # `sorted` es estable: los que no son el administrador quedan en el orden de llegada.
    members = sorted(members, key=lambda member: member.user_id != group.admin_id)
    return GroupDetail(group=group, members=members)


async def edit_group(
    group: Group,
    *,
    name: str | None = None,
    description: str | None = None,
    groups: GroupRepository,
) -> Group:
    """Cambia el nombre o la descripción de un grupo que el usuario administra.

    `None` deja el campo como está; una descripción vacía la borra.
    """
    edited = replace(
        group,
        name=group.name if name is None else normalize_group_name(name),
        description=(
            group.description if description is None else normalize_group_description(description)
        ),
    )
    await groups.update(edited)
    return edited
