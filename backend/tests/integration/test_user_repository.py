"""Repositorio de usuarios contra PostgreSQL."""

from collections.abc import AsyncIterator
from uuid import uuid7

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.users import SqlAlchemyUserRepository
from prestamos.domain.users import User, UsernameTakenError
from tests.fakes import NOW


def make_user(username: str) -> User:
    return User(id=uuid7(), username=username, password_hash="hash", created_at=NOW)


@pytest.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Una sesión con su transacción, como la de un request; se confirma al terminar."""
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        yield session


async def read_back(engine: AsyncEngine, username: str) -> User | None:
    """Lee con otra sesión, para ver lo que quedó guardado y no lo que hay en memoria."""
    async with AsyncSession(engine) as other:
        return await SqlAlchemyUserRepository(other).get_by_username(username)


async def test_add_and_find(session: AsyncSession) -> None:
    users = SqlAlchemyUserRepository(session)
    mati = make_user("mati")

    await users.add(mati)

    assert await users.get_by_id(mati.id) == mati
    assert await users.get_by_username("mati") == mati


async def test_saved_user_survives_the_commit(engine: AsyncEngine) -> None:
    mati = make_user("mati")
    async with AsyncSession(engine) as session, session.begin():
        await SqlAlchemyUserRepository(session).add(mati)

    assert await read_back(engine, "mati") == mati


async def test_missing_user_is_none(session: AsyncSession) -> None:
    users = SqlAlchemyUserRepository(session)

    assert await users.get_by_id(uuid7()) is None
    assert await users.get_by_username("nadie") is None


async def test_taken_username_raises_and_keeps_the_transaction_usable(
    engine: AsyncEngine,
) -> None:
    async with AsyncSession(engine) as session, session.begin():
        users = SqlAlchemyUserRepository(session)
        await users.add(make_user("mati"))

        with pytest.raises(UsernameTakenError):
            await users.add(make_user("mati"))

        await users.add(make_user("juan"))

    assert await read_back(engine, "mati") is not None
    assert await read_back(engine, "juan") is not None
