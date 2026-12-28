"""Invitaciones a un grupo y su máquina de estados (RN-06).

El administrador invita y el invitado acepta o rechaza; solo pasa a ser miembro si
acepta. Mientras está pendiente, el administrador puede cancelarla.

    PENDING ──accept()──▶ ACCEPTED
       ├─────reject()──▶ REJECTED
       └─────cancel()──▶ CANCELLED

Los tres estados de llegada son finales: ninguna transición sale de ellos. Las
invitaciones resueltas no se borran, y se puede volver a invitar con una nueva.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from prestamos.domain.errors import DomainError

# La búsqueda de usuarios para invitar pide al menos 2 caracteres y devuelve hasta 10.
CANDIDATE_SEARCH_MIN_LENGTH = 2
CANDIDATE_SEARCH_LIMIT = 10


class SearchTextTooShortError(DomainError):
    message = f"Escribí al menos {CANDIDATE_SEARCH_MIN_LENGTH} letras para buscar."


class InvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

    @property
    def is_final(self) -> bool:
        return self is not InvitationStatus.PENDING


class InvitationNotPendingError(DomainError):
    message = "Esa invitación ya fue respondida o cancelada."


@dataclass(frozen=True)
class Invitation:
    """Una invitación de `invited_by` para que `invitee_id` entre al grupo.

    Es inmutable: cada transición devuelve una invitación nueva.
    """

    id: UUID
    group_id: UUID
    invitee_id: UUID
    invited_by: UUID
    status: InvitationStatus
    created_at: datetime
    responded_at: datetime | None

    def accept(self, now: datetime) -> Invitation:
        return self._resolve(InvitationStatus.ACCEPTED, now)

    def reject(self, now: datetime) -> Invitation:
        return self._resolve(InvitationStatus.REJECTED, now)

    def cancel(self, now: datetime) -> Invitation:
        return self._resolve(InvitationStatus.CANCELLED, now)

    def _resolve(self, status: InvitationStatus, now: datetime) -> Invitation:
        if self.status.is_final:
            raise InvitationNotPendingError
        return replace(self, status=status, responded_at=now)


class AlreadyInvitedError(DomainError):
    message = "Ya tiene una invitación pendiente a este grupo."


class AlreadyMemberError(DomainError):
    message = "Ya es miembro del grupo."


class InvitationNotFoundError(DomainError):
    """La invitación no existe, o no es para quien la pide: para él es lo mismo."""

    message = "Esa invitación no existe."
