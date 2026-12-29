"""Casos de uso de las membresías: invitar, responder, quitar y salir (RN-06 a RN-08a).

Los que reciben un `Group` ya autorizado (por ejemplo, con `get_admin_group`) no vuelven a
verificar quién es el usuario: eso lo garantiza quien los llama.
"""

from dataclasses import dataclass
from uuid import UUID, uuid7

from prestamos.domain.groups import (
    Group,
    GroupNotFoundError,
    MemberNotFoundError,
    Membership,
    ensure_can_leave,
    ensure_nothing_in_play,
)
from prestamos.domain.invitations import (
    CANDIDATE_SEARCH_LIMIT,
    CANDIDATE_SEARCH_MIN_LENGTH,
    AlreadyMemberError,
    Invitation,
    InvitationNotFoundError,
    InvitationStatus,
    SearchTextTooShortError,
)
from prestamos.domain.users import InvalidUsernameError, User, UserNotFoundError, normalize_username
from prestamos.ports.clock import Clock
from prestamos.ports.groups import GroupRepository, ItemsInPlay
from prestamos.ports.invitations import InvitationRepository, PendingInvitation
from prestamos.ports.items import ItemRepository
from prestamos.ports.users import UserRepository


@dataclass(frozen=True)
class MembershipPorts:
    """Los puertos que usan los casos de uso de membresías, en un solo parámetro.

    Son muchos para pasarlos de a uno (Ruff permite hasta 5 parámetros por función).
    """

    users: UserRepository
    groups: GroupRepository
    invitations: InvitationRepository
    items_in_play: ItemsInPlay
    items: ItemRepository
    clock: Clock


async def search_candidates(group: Group, text: str, *, ports: MembershipPorts) -> list[User]:
    """Usuarios para invitar a `group` cuyo nombre contiene `text`, sin distinguir mayúsculas.

    No incluye a los miembros (el administrador también lo es) ni a quienes ya tienen una
    invitación pendiente.
    """
    normalized = text.strip().lower()
    if len(normalized) < CANDIDATE_SEARCH_MIN_LENGTH:
        raise SearchTextTooShortError
    return await ports.users.search_candidates(group.id, normalized, CANDIDATE_SEARCH_LIMIT)


async def invite_user(
    group: Group,
    username: str,
    inviter: User,
    *,
    ports: MembershipPorts,
) -> Invitation:
    """Invita a `username` a un grupo que `inviter` administra.

    Lanza `UserNotFoundError` si no existe, `AlreadyMemberError` si ya es miembro y
    `AlreadyInvitedError` (desde el repositorio) si ya tiene una invitación pendiente.
    """
    try:
        invitee = await ports.users.get_by_username(normalize_username(username))
    except InvalidUsernameError:
        invitee = None
    if invitee is None:
        raise UserNotFoundError
    if await ports.groups.get_membership(group.id, invitee.id) is not None:
        raise AlreadyMemberError
    invitation = Invitation(
        id=uuid7(),
        group_id=group.id,
        invitee_id=invitee.id,
        invited_by=inviter.id,
        status=InvitationStatus.PENDING,
        created_at=ports.clock.now(),
        responded_at=None,
    )
    # Si ya hay una pendiente, decide el repositorio (el índice único de la base), así
    # dos invitaciones simultáneas no pasan las dos.
    await ports.invitations.add(invitation)
    return invitation


async def list_group_invitations(
    group: Group, *, ports: MembershipPorts
) -> list[PendingInvitation]:
    """Las invitaciones pendientes de un grupo que el usuario administra."""
    return await ports.invitations.list_pending_for_group(group.id)


async def cancel_invitation(group: Group, invitation_id: UUID, *, ports: MembershipPorts) -> None:
    """Cancela una invitación pendiente de un grupo que el usuario administra."""
    invitation = await ports.invitations.get_for_update(invitation_id)
    if invitation is None or invitation.group_id != group.id:
        raise InvitationNotFoundError
    await ports.invitations.save(invitation.cancel(ports.clock.now()))


async def list_my_invitations(user: User, *, ports: MembershipPorts) -> list[PendingInvitation]:
    """Las invitaciones pendientes que recibió `user`."""
    return await ports.invitations.list_pending_for_invitee(user.id)


async def accept_invitation(invitation_id: UUID, user: User, *, ports: MembershipPorts) -> Group:
    """Acepta una invitación de `user`: pasa a ser miembro del grupo, que se devuelve."""
    invitation = await _get_own_invitation(invitation_id, user, ports=ports)
    now = ports.clock.now()
    await ports.invitations.save(invitation.accept(now))
    await ports.groups.add_member(
        Membership(group_id=invitation.group_id, user_id=user.id, joined_at=now)
    )
    group = await ports.groups.get(invitation.group_id)
    if group is None:  # No pasa: la invitación tiene una FK al grupo, y los grupos no se borran.
        raise GroupNotFoundError
    return group


async def reject_invitation(invitation_id: UUID, user: User, *, ports: MembershipPorts) -> None:
    """Rechaza una invitación de `user`. No pasa a ser miembro."""
    invitation = await _get_own_invitation(invitation_id, user, ports=ports)
    await ports.invitations.save(invitation.reject(ports.clock.now()))


async def _get_own_invitation(
    invitation_id: UUID, user: User, *, ports: MembershipPorts
) -> Invitation:
    """La invitación bloqueada hasta el final de la transacción, si es para `user`.

    Una invitación para otro no existe para él (`InvitationNotFoundError`). El bloqueo
    hace que aceptar y cancelar a la vez no resuelvan los dos la misma invitación.
    """
    invitation = await ports.invitations.get_for_update(invitation_id)
    if invitation is None or invitation.invitee_id != user.id:
        raise InvitationNotFoundError
    return invitation


async def remove_member(group: Group, user_id: UUID, *, ports: MembershipPorts) -> None:
    """Quita a `user_id` de un grupo que el usuario administra (RN-05, RN-08, RN-08a)."""
    ensure_can_leave(group, user_id)
    await _remove_if_nothing_in_play(group, user_id, ports=ports)


async def leave_group(group: Group, user: User, *, ports: MembershipPorts) -> None:
    """`user` sale de un grupo del que es miembro (RN-07, RN-08, RN-08a)."""
    ensure_can_leave(group, user.id)
    await _remove_if_nothing_in_play(group, user.id, ports=ports)


async def _remove_if_nothing_in_play(
    group: Group, user_id: UUID, *, ports: MembershipPorts
) -> None:
    """Quita al miembro si no tiene nada en juego, con sus objetos del grupo sin grupo.

    Antes de verificar RN-08 bloquea su membresía y sus objetos del grupo: un pedido que
    llega a la vez espera, o encuentra al miembro ya afuera (ver ADR 0006). Sin esos
    bloqueos, el pedido se colaría entre la verificación y el borrado.
    """
    if await ports.groups.get_membership_for_update(group.id, user_id) is None:
        raise MemberNotFoundError
    await ports.items.lock_owned_in_group(group.id, user_id)
    ensure_nothing_in_play(
        has_items_in_play=await ports.items_in_play.has_items_in_play(group.id, user_id)
    )
    # Sus objetos del grupo quedan sin grupo (S-04): ya no es miembro (RN-10). RN-08
    # garantiza que en este momento todos están en su poder, como exige RN-11.
    await ports.items.remove_from_group(group.id, user_id)
    await ports.groups.remove_member(group.id, user_id)
