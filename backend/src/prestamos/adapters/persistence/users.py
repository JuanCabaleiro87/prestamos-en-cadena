"""Repositorio de usuarios con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.models import UserRecord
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
        # Provisorio: la consulta llega con sus tests de integración en la tarea 4.4 del
        # cambio grupos-y-membresias, cuando existan las tablas de grupos e invitaciones.
        raise NotImplementedError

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
