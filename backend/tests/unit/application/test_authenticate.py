"""Caso de uso: iniciar sesión con usuario y contraseña."""

import pytest

from prestamos.application.auth import authenticate, register_user
from prestamos.domain.users import InvalidCredentialsError, User
from tests.fakes import FakePasswordHasher, FixedClock, InMemoryUserRepository

PASSWORD = "una-clave-larga"


@pytest.fixture
async def juan(
    users: InMemoryUserRepository, hasher: FakePasswordHasher, clock: FixedClock
) -> User:
    return await register_user("juan_99", PASSWORD, users=users, hasher=hasher, clock=clock)


async def test_correct_credentials_regardless_of_case(
    juan: User, users: InMemoryUserRepository, hasher: FakePasswordHasher
) -> None:
    user = await authenticate("JUAN_99", PASSWORD, users=users, hasher=hasher)

    assert user == juan


@pytest.mark.usefixtures("juan")
async def test_wrong_password(users: InMemoryUserRepository, hasher: FakePasswordHasher) -> None:
    with pytest.raises(InvalidCredentialsError) as error:
        await authenticate("juan_99", "otra-clave-larga", users=users, hasher=hasher)

    assert error.value.message == InvalidCredentialsError.message


@pytest.mark.parametrize("username", ["nadie", "x"])
async def test_unknown_or_malformed_username_fails_the_same_way(
    username: str, users: InMemoryUserRepository, hasher: FakePasswordHasher
) -> None:
    with pytest.raises(InvalidCredentialsError) as error:
        await authenticate(username, PASSWORD, users=users, hasher=hasher)

    assert error.value.message == InvalidCredentialsError.message


async def test_unknown_username_still_verifies_a_password(
    users: InMemoryUserRepository, hasher: FakePasswordHasher
) -> None:
    """Sin esta verificación de relleno, el login respondería más rápido y delataría al usuario."""
    with pytest.raises(InvalidCredentialsError):
        await authenticate("nadie", PASSWORD, users=users, hasher=hasher)

    assert hasher.dummy_verifications == [PASSWORD]


@pytest.mark.usefixtures("juan")
async def test_existing_username_does_not_need_the_dummy_verification(
    users: InMemoryUserRepository, hasher: FakePasswordHasher
) -> None:
    with pytest.raises(InvalidCredentialsError):
        await authenticate("juan_99", "otra-clave-larga", users=users, hasher=hasher)

    assert hasher.dummy_verifications == []
