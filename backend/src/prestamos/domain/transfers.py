"""El pedido de un objeto y su máquina de estados (RN-19 a RN-23a).

Un pedido cubre todo el traspaso, desde que alguien pide el objeto hasta que lo recibe
(o hasta que se rechaza o se cancela). En la interfaz se llama "pedido".

    PENDING ──(todas las aprobaciones)──▶ APPROVED ──confirm()──▶ COMPLETED
       ├──reject()──▶ REJECTED
       └──cancel()──▶ CANCELLED ◀──cancel()── APPROVED

Cada transición valida primero quién la hace (403) y después si es el momento (409),
así la respuesta a quien no le corresponde no depende del estado del pedido.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from prestamos.domain.errors import DomainError
from prestamos.domain.items import Item, ensure_requestable


class TransferStatus(StrEnum):
    PENDING = "pending"  # esperando aprobaciones
    APPROVED = "approved"  # aprobado, esperando que quien lo pidió confirme la entrega
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

    @property
    def is_active(self) -> bool:
        return self in {TransferStatus.PENDING, TransferStatus.APPROVED}


class TransferAction(StrEnum):
    """Lo que un participante puede hacer con un pedido, en el orden en que se muestra."""

    APPROVE = "approve"
    REJECT = "reject"
    CONFIRM = "confirm"
    CANCEL = "cancel"


class TransferNotFoundError(DomainError):
    """El pedido no existe, o el usuario no participa de él: para él es lo mismo."""

    message = "Ese pedido no existe (o no participás de él)."


class NotTransferParticipantActionError(DomainError):
    message = "Esa acción no te corresponde en este pedido."


class TransferAlreadyAnsweredError(DomainError):
    message = "Ya respondiste este pedido."


class TransferNotPendingError(DomainError):
    message = "Ese pedido ya no está esperando respuestas."


class TransferNotApprovedError(DomainError):
    message = "Todavía faltan aprobaciones: el objeto no se puede entregar."


class TransferClosedError(DomainError):
    message = "Ese traspaso ya terminó."


@dataclass(frozen=True)
class Transfer:
    """El pedido de `requester_id` por un objeto que tiene `holder_id`.

    `holder_id` es quien tenía el objeto al pedirlo, y no cambia mientras dura el traspaso
    (RN-21). `needs_owner_approval` se decide al pedir (RN-20): cambiar `consultar`
    después no cambia las reglas de un pedido en curso. Es inmutable: cada transición
    devuelve un pedido nuevo.
    """

    id: UUID
    item_id: UUID
    requester_id: UUID
    holder_id: UUID
    owner_id: UUID
    needs_owner_approval: bool
    status: TransferStatus
    created_at: datetime
    holder_approved_at: datetime | None = None
    owner_approved_at: datetime | None = None
    closed_at: datetime | None = None
    closed_by: UUID | None = None

    def approve(self, user_id: UUID, now: datetime) -> Transfer:
        """Registra la aprobación de quien tiene el objeto o del dueño (RN-19, RN-20).

        Si el dueño tiene el objeto, su aprobación como tenedor alcanza. Cuando están
        todas las necesarias, en cualquier orden, el pedido queda aprobado (RN-20a).
        """
        self._ensure_answerable(user_id)
        approved = replace(
            self,
            holder_approved_at=now if user_id == self.holder_id else self.holder_approved_at,
            owner_approved_at=(
                now
                if user_id == self.owner_id and self.needs_owner_approval
                else self.owner_approved_at
            ),
        )
        if not approved._missing_approvers():
            return replace(approved, status=TransferStatus.APPROVED)
        return approved

    def reject(self, user_id: UUID, now: datetime) -> Transfer:
        """Rechaza el pedido alguien cuya aprobación falta, y el pedido se cae (RN-20a).

        Quien ya aprobó y se arrepiente cancela el traspaso.
        """
        self._ensure_answerable(user_id)
        return self._close(TransferStatus.REJECTED, user_id, now)

    def cancel(self, user_id: UUID, now: datetime) -> Transfer:
        """El dueño, quien tiene el objeto o quien lo pidió cancelan el traspaso (RN-23a)."""
        if user_id not in self.participants:
            raise NotTransferParticipantActionError
        if not self.status.is_active:
            raise TransferClosedError
        return self._close(TransferStatus.CANCELLED, user_id, now)

    def confirm(self, user_id: UUID, now: datetime) -> Transfer:
        """Quien pidió el objeto confirma que lo recibió (RN-22). Solo con el pedido aprobado."""
        if user_id != self.requester_id:
            raise NotTransferParticipantActionError
        if self.status is TransferStatus.PENDING:
            raise TransferNotApprovedError
        if self.status is not TransferStatus.APPROVED:
            raise TransferClosedError
        return self._close(TransferStatus.COMPLETED, user_id, now)

    def actions_for(self, user_id: UUID) -> tuple[TransferAction, ...]:
        """Las acciones que `user_id` puede hacer ahora, para que la interfaz no repita
        las reglas: aprobar y rechazar si falta su aprobación, confirmar si es quien lo
        pidió y está aprobado, y cancelar si participa y el traspaso sigue en curso.
        """
        actions: list[TransferAction] = []
        if self.status is TransferStatus.PENDING and user_id in self._missing_approvers():
            actions += [TransferAction.APPROVE, TransferAction.REJECT]
        if self.status is TransferStatus.APPROVED and user_id == self.requester_id:
            actions.append(TransferAction.CONFIRM)
        if self.status.is_active and user_id in self.participants:
            actions.append(TransferAction.CANCEL)
        return tuple(actions)

    @property
    def participants(self) -> frozenset[UUID]:
        """Quien lo pidió, quien tiene el objeto y su dueño: los únicos que ven el pedido."""
        return frozenset({self.requester_id, self.holder_id, self.owner_id})

    def _close(self, status: TransferStatus, user_id: UUID, now: datetime) -> Transfer:
        return replace(self, status=status, closed_by=user_id, closed_at=now)

    def _approvers(self) -> set[UUID]:
        approvers = {self.holder_id}
        if self.needs_owner_approval:
            approvers.add(self.owner_id)
        return approvers

    def _missing_approvers(self) -> set[UUID]:
        missing: set[UUID] = set()
        if self.holder_approved_at is None:
            missing.add(self.holder_id)
        if self.needs_owner_approval and self.owner_approved_at is None:
            missing.add(self.owner_id)
        return missing

    def _ensure_answerable(self, user_id: UUID) -> None:
        if user_id not in self._approvers():
            raise NotTransferParticipantActionError
        if user_id not in self._missing_approvers():
            raise TransferAlreadyAnsweredError
        if self.status is not TransferStatus.PENDING:
            raise TransferNotPendingError


def request_transfer(
    item: Item, requester_id: UUID, *, transfer_id: UUID, now: datetime
) -> tuple[Item, Transfer]:
    """Pide el objeto: el pedido va a quien lo tiene y el objeto pasa a en traspaso.

    Aplica las reglas de qué se puede pedir (RN-18, S-09). Devuelve el objeto en
    traspaso y el pedido pendiente.
    """
    ensure_requestable(item, requester_id)
    transfer = Transfer(
        id=transfer_id,
        item_id=item.id,
        requester_id=requester_id,
        holder_id=item.holder_id,
        owner_id=item.owner_id,
        needs_owner_approval=item.requires_approval and item.holder_id != item.owner_id,
        status=TransferStatus.PENDING,
        created_at=now,
    )
    return item.start_transfer(), transfer
