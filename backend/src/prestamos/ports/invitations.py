"""Puerto del repositorio de invitaciones."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from prestamos.domain.invitations import Invitation


@dataclass(frozen=True)
class PendingInvitation:
    """Una invitación pendiente con los nombres que se muestran en los listados."""

    id: UUID
    group_id: UUID
    group_name: str
    invitee_id: UUID
    invitee_username: str
    invited_by_username: str
    created_at: datetime


class InvitationRepository(Protocol):
    async def add(self, invitation: Invitation) -> None:
        """Guarda una invitación nueva.

        Lanza `AlreadyInvitedError` si el usuario ya tiene una pendiente en ese grupo,
        aunque la otra haya llegado al mismo tiempo: lo decide el almacenamiento.
        """
        ...

    async def get_for_update(self, invitation_id: UUID) -> Invitation | None:
        """Lee la invitación y la bloquea hasta el final de la transacción.

        Así, aceptar y cancelar a la vez no pueden resolver los dos la misma invitación.
        """
        ...

    async def save(self, invitation: Invitation) -> None: ...

    async def list_pending_for_group(self, group_id: UUID) -> list[PendingInvitation]:
        """Las pendientes del grupo, de la más vieja a la más nueva."""
        ...

    async def list_pending_for_invitee(self, user_id: UUID) -> list[PendingInvitation]:
        """Las pendientes del usuario, de la más vieja a la más nueva."""
        ...
