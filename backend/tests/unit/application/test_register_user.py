"""Caso de uso: registrar una cuenta."""

import pytest

from prestamos.application.auth import register_user
from prestamos.domain.users import (
    InvalidPasswordError,
    InvalidUsernameError,
    UsernameTakenError,
)
from tests.fakes import NOW, FakePasswordHasher, FixedClock, InMemoryUserRepository

PASSWORD = "una-clave-larga"


async def test_creates_the_account_with_the_normalized_username(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    user = await register_user("Mati_Taladro", PASSWORD, users=users, hasher=hasher, clock=clock)

    assert user.username == "mati_taladro"
    assert user.created_at == NOW
    assert await users.get_by_id(user.id) == user


async def test_stores_only_the_hash(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    user = await register_user("mati", PASSWORD, users=users, hasher=hasher, clock=clock)

    assert user.password_hash != PASSWORD
    assert await hasher.verify(user.password_hash, PASSWORD)


async def test_each_account_gets_its_own_id(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    first = await register_user("mati", PASSWORD, users=users, hasher=hasher, clock=clock)
    second = await register_user("juan", PASSWORD, users=users, hasher=hasher, clock=clock)

    assert first.id != second.id


async def test_rejects_a_taken_username_regardless_of_case(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    await register_user("juan", PASSWORD, users=users, hasher=hasher, clock=clock)

    with pytest.raises(UsernameTakenError):
        await register_user("Juan", PASSWORD, users=users, hasher=hasher, clock=clock)


async def test_rejects_an_invalid_username(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    with pytest.raises(InvalidUsernameError):
        await register_user("ab", PASSWORD, users=users, hasher=hasher, clock=clock)

    assert users.users == {}


async def test_rejects_an_invalid_password(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> None:
    with pytest.raises(InvalidPasswordError):
        await register_user("mati", "corta", users=users, hasher=hasher, clock=clock)

    assert users.users == {}
