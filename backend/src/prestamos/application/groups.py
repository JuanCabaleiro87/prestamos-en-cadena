"""Casos de uso de los grupos: crearlos, listarlos, verlos y editarlos (RN-03 a RN-05)."""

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
from prestamos.ports.groups import GroupRepository, GroupSummary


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
