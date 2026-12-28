"""Routers de membresías: lo que hace el administrador en su grupo y lo que hace el invitado.

- `group_router` (`/groups/{group_id}/...`): buscar a quién invitar, invitar, ver y cancelar
  las invitaciones pendientes, quitar miembros y salir del grupo.
- `invitations_router` (`/invitations`): las invitaciones que recibí, para aceptarlas o
  rechazarlas.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field

from prestamos.adapters.http.auth import UserResponse
from prestamos.adapters.http.dependencies import AdminGroup, CurrentUser, MemberGroup, Memberships
from prestamos.adapters.http.errors import error_responses
from prestamos.adapters.http.groups import NOT_A_MEMBER, NOT_THE_ADMIN, GroupResponse
from prestamos.application.memberships import (
    accept_invitation,
    cancel_invitation,
    invite_user,
    leave_group,
    list_group_invitations,
    list_my_invitations,
    reject_invitation,
    remove_member,
    search_candidates,
)
from prestamos.domain.invitations import Invitation, InvitationStatus
from prestamos.domain.users import USERNAME_MAX_LENGTH
from prestamos.ports.invitations import PendingInvitation

group_router = APIRouter(prefix="/groups/{group_id}", tags=["membresías"])
invitations_router = APIRouter(prefix="/invitations", tags=["membresías"])


class InviteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=USERNAME_MAX_LENGTH, examples=["mati"])


class InvitationResponse(BaseModel):
    id: UUID
    group_id: UUID
    invitee_id: UUID
    status: InvitationStatus
    created_at: datetime

    @classmethod
    def from_invitation(cls, invitation: Invitation) -> InvitationResponse:
        return cls(
            id=invitation.id,
            group_id=invitation.group_id,
            invitee_id=invitation.invitee_id,
            status=invitation.status,
            created_at=invitation.created_at,
        )


class PendingInvitationResponse(BaseModel):
    """Una invitación pendiente, con los nombres para mostrarla."""

    id: UUID
    group_id: UUID
    group_name: str
    invitee_id: UUID
    invitee_username: str
    invited_by_username: str
    created_at: datetime

    @classmethod
    def from_pending(cls, pending: PendingInvitation) -> PendingInvitationResponse:
        return cls(
            id=pending.id,
            group_id=pending.group_id,
            group_name=pending.group_name,
            invitee_id=pending.invitee_id,
            invitee_username=pending.invitee_username,
            invited_by_username=pending.invited_by_username,
            created_at=pending.created_at,
        )


@group_router.get(
    "/candidates",
    summary="Buscar a quién invitar",
    responses=error_responses(
        {**NOT_THE_ADMIN, status.HTTP_422_UNPROCESSABLE_CONTENT: "Texto de menos de 2 letras."}
    ),
)
async def candidates(
    group: AdminGroup,
    ports: Memberships,
    q: Annotated[str, Query(max_length=USERNAME_MAX_LENGTH, description="Parte del nombre.")],
) -> list[UserResponse]:
    """Hasta 10 usuarios cuyo nombre contiene el texto, sin miembros ni invitados pendientes."""
    return [UserResponse.from_user(user) for user in await search_candidates(group, q, ports=ports)]


@group_router.post(
    "/invitations",
    status_code=status.HTTP_201_CREATED,
    summary="Invitar a un usuario",
    responses=error_responses(
        {
            **NOT_THE_ADMIN,
            status.HTTP_404_NOT_FOUND: "El grupo no existe, o el usuario invitado no existe.",
            status.HTTP_409_CONFLICT: "Ya es miembro, o ya tiene una invitación pendiente.",
        }
    ),
)
async def invite(
    body: InviteRequest, group: AdminGroup, user: CurrentUser, ports: Memberships
) -> InvitationResponse:
    invitation = await invite_user(group, body.username, user, ports=ports)
    return InvitationResponse.from_invitation(invitation)


@group_router.get(
    "/invitations",
    summary="Invitaciones pendientes del grupo",
    responses=error_responses(NOT_THE_ADMIN),
)
async def group_invitations(
    group: AdminGroup, ports: Memberships
) -> list[PendingInvitationResponse]:
    pending = await list_group_invitations(group, ports=ports)
    return [PendingInvitationResponse.from_pending(p) for p in pending]


@group_router.delete(
    "/invitations/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cancelar una invitación",
    responses=error_responses(
        {
            **NOT_THE_ADMIN,
            status.HTTP_404_NOT_FOUND: "El grupo o la invitación no existen.",
            status.HTTP_409_CONFLICT: "La invitación ya fue respondida o cancelada.",
        }
    ),
)
async def cancel(invitation_id: UUID, group: AdminGroup, ports: Memberships) -> None:
    await cancel_invitation(group, invitation_id, ports=ports)


LEAVE_CONFLICT = {
    status.HTTP_409_CONFLICT: (
        "El administrador no puede dejar su grupo, o la persona tiene objetos en juego."
    )
}


@group_router.delete(
    "/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Quitar a un miembro",
    responses=error_responses(
        {
            **NOT_THE_ADMIN,
            status.HTTP_404_NOT_FOUND: "El grupo no existe, o esa persona no es miembro.",
            **LEAVE_CONFLICT,
        }
    ),
)
async def remove(user_id: UUID, group: AdminGroup, ports: Memberships) -> None:
    """No se puede quitar a quien tiene objetos en juego en el grupo (RN-08)."""
    await remove_member(group, user_id, ports=ports)


@group_router.post(
    "/leave",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Salir del grupo",
    responses=error_responses({**NOT_A_MEMBER, **LEAVE_CONFLICT}),
)
async def leave(group: MemberGroup, user: CurrentUser, ports: Memberships) -> None:
    """El administrador no puede salir (RN-08a), ni nadie con objetos en juego (RN-08)."""
    await leave_group(group, user, ports=ports)


@invitations_router.get("", summary="Mis invitaciones pendientes")
async def my_invitations(user: CurrentUser, ports: Memberships) -> list[PendingInvitationResponse]:
    return [
        PendingInvitationResponse.from_pending(p)
        for p in await list_my_invitations(user, ports=ports)
    ]


ANSWER_ERRORS = {
    status.HTTP_404_NOT_FOUND: "La invitación no existe, o no es para mí.",
    status.HTTP_409_CONFLICT: "La invitación ya fue respondida o cancelada.",
}


@invitations_router.post(
    "/{invitation_id}/accept",
    summary="Aceptar una invitación",
    responses=error_responses(ANSWER_ERRORS),
)
async def accept(invitation_id: UUID, user: CurrentUser, ports: Memberships) -> GroupResponse:
    """Paso a ser miembro del grupo, que se devuelve."""
    group = await accept_invitation(invitation_id, user, ports=ports)
    return GroupResponse.from_group(group)


@invitations_router.post(
    "/{invitation_id}/reject",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Rechazar una invitación",
    responses=error_responses(ANSWER_ERRORS),
)
async def reject(invitation_id: UUID, user: CurrentUser, ports: Memberships) -> None:
    await reject_invitation(invitation_id, user, ports=ports)
