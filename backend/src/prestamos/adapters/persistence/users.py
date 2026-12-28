"""Repositorio de usuarios con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import InvitationRecord, MembershipRecord, UserRecord
from prestamos.domain.invitations import InvitationStatus
from prestamos.domain.users import User, UsernameTakenError

# Nombre que la convención de `database.py` le da al índice único de `users.username`.
_USERNAME_CONSTRAINT = "uq_users_username"


class SqlAlchemyUserRepository:
    """Implementa el puerto `UserRepository` sobre la sesión del request.

    No confirma la transacción: eso lo hace quien abrió la sesión (un request, un test).
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        record = await self._session.get(UserRecord, user_id)
        return _to_domain(record) if record else None

    async def get_by_username(self, username: str) -> User | None:
        record = await self._session.scalar(
            select(UserRecord).where(UserRecord.username == username)
        )
        return _to_domain(record) if record else None

    async def search_candidates(self, group_id: UUID, text: str, limit: int) -> list[User]:
        is_member = exists().where(
            MembershipRecord.group_id == group_id, MembershipRecord.user_id == UserRecord.id
        )
        is_invited = exists().where(
            InvitationRecord.group_id == group_id,
            InvitationRecord.invitee_id == UserRecord.id,
            InvitationRecord.status == InvitationStatus.PENDING,
        )
        records = await self._session.scalars(
            select(UserRecord)
            # `autoescape` escapa `%`, `_` y el carácter de escape: el texto se busca
            # literal, y "a_b" no encuentra "axb". Los nombres ya están en minúsculas.
            .where(UserRecord.username.contains(text, autoescape=True), ~is_member, ~is_invited)
            .order_by(UserRecord.username)
            .limit(limit)
        )
        return [_to_domain(record) for record in records]

    async def add(self, user: User) -> None:
        try:
            # Un savepoint: si el insert falla, se revierte solo el insert y la transacción
            # del request sigue usable. El flush manda el insert ya, para enterarse acá
            # (y no recién en el commit) si el nombre estaba tomado.
            async with self._session.begin_nested():
                self._session.add(_to_record(user))
                await self._session.flush()
        except IntegrityError as error:
            if _USERNAME_CONSTRAINT in str(error.orig):
                raise UsernameTakenError from error
            raise


def _to_domain(record: UserRecord) -> User:
    return User(
        id=record.id,
        username=record.username,
        password_hash=record.password_hash,
        created_at=record.created_at,
    )


def _to_record(user: User) -> UserRecord:
    return UserRecord(
        id=user.id,
        username=user.username,
        password_hash=user.password_hash,
        created_at=user.created_at,
    )
