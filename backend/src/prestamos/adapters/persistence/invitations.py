"""Repositorio de invitaciones con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import ColumnElement, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from prestamos.adapters.persistence.models import GroupRecord, InvitationRecord, UserRecord
from prestamos.domain.invitations import AlreadyInvitedError, Invitation, InvitationStatus
from prestamos.ports.invitations import PendingInvitation

# Índice único parcial de `models.py`: una sola invitación pendiente por usuario y grupo.
_PENDING_CONSTRAINT = "uq_invitations_pending"


class SqlAlchemyInvitationRepository:
    """Implementa el puerto `InvitationRepository` sobre la sesión del request."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, invitation: Invitation) -> None:
        try:
            # Savepoint y flush: si ya hay una pendiente, el índice lo rechaza acá y la
            # transacción del request sigue usable.
            async with self._session.begin_nested():
                self._session.add(_to_record(invitation))
                await self._session.flush()
        except IntegrityError as error:
            if _PENDING_CONSTRAINT in str(error.orig):
                raise AlreadyInvitedError from error
            raise

    async def get_for_update(self, invitation_id: UUID) -> Invitation | None:
        record = await self._session.scalar(
            select(InvitationRecord)
            .where(InvitationRecord.id == invitation_id)
            # SELECT ... FOR UPDATE: otra transacción que quiera la misma fila espera a que
            # esta termine. `populate_existing` relee la fila aunque la sesión ya la tenga
            # en memoria, así se ve lo que dejó la otra transacción.
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return _to_domain(record) if record else None

    async def save(self, invitation: Invitation) -> None:
        record = await self._session.get_one(InvitationRecord, invitation.id)
        record.status = invitation.status
        record.responded_at = invitation.responded_at
        await self._session.flush()

    async def list_pending_for_group(self, group_id: UUID) -> list[PendingInvitation]:
        return await self._pending(InvitationRecord.group_id == group_id)

    async def list_pending_for_invitee(self, user_id: UUID) -> list[PendingInvitation]:
        return await self._pending(InvitationRecord.invitee_id == user_id)

    async def _pending(self, condition: ColumnElement[bool]) -> list[PendingInvitation]:
        invitee = aliased(UserRecord)
        inviter = aliased(UserRecord)
        rows = await self._session.execute(
            select(InvitationRecord, GroupRecord.name, invitee.username, inviter.username)
            .join(GroupRecord, GroupRecord.id == InvitationRecord.group_id)
            .join(invitee, invitee.id == InvitationRecord.invitee_id)
            .join(inviter, inviter.id == InvitationRecord.invited_by)
            .where(InvitationRecord.status == InvitationStatus.PENDING, condition)
            .order_by(InvitationRecord.created_at, InvitationRecord.id)
        )
        return [
            PendingInvitation(
                id=record.id,
                group_id=record.group_id,
                group_name=group_name,
                invitee_id=record.invitee_id,
                invitee_username=invitee_username,
                invited_by_username=inviter_username,
                created_at=record.created_at,
            )
            for record, group_name, invitee_username, inviter_username in rows
        ]


def _to_domain(record: InvitationRecord) -> Invitation:
    return Invitation(
        id=record.id,
        group_id=record.group_id,
        invitee_id=record.invitee_id,
        invited_by=record.invited_by,
        status=InvitationStatus(record.status),
        created_at=record.created_at,
        responded_at=record.responded_at,
    )


def _to_record(invitation: Invitation) -> InvitationRecord:
    return InvitationRecord(
        id=invitation.id,
        group_id=invitation.group_id,
        invitee_id=invitation.invitee_id,
        invited_by=invitation.invited_by,
        status=invitation.status,
        created_at=invitation.created_at,
        responded_at=invitation.responded_at,
    )
