"""Hash de contraseñas con argon2."""

import argon2
import pytest

from prestamos.adapters.security.passwords import Argon2PasswordHasher

PASSWORD = "una-clave-larga"


@pytest.fixture(scope="module")
def hasher() -> Argon2PasswordHasher:
    """El hasher con los parámetros reales, los mismos que usa la app."""
    return Argon2PasswordHasher()


async def test_hash_is_argon2id_and_not_the_password(hasher: Argon2PasswordHasher) -> None:
    password_hash = await hasher.hash(PASSWORD)

    assert password_hash.startswith("$argon2id$")
    assert PASSWORD not in password_hash


async def test_same_password_gives_different_hashes(hasher: Argon2PasswordHasher) -> None:
    """Cada hash lleva su propia sal: dos cuentas con la misma contraseña no se delatan."""
    assert await hasher.hash(PASSWORD) != await hasher.hash(PASSWORD)


async def test_verify_correct_and_incorrect_password(hasher: Argon2PasswordHasher) -> None:
    password_hash = await hasher.hash(PASSWORD)

    assert await hasher.verify(password_hash, PASSWORD) is True
    assert await hasher.verify(password_hash, "otra-clave-larga") is False


async def test_verify_with_a_corrupt_hash_is_false(hasher: Argon2PasswordHasher) -> None:
    assert await hasher.verify("no-es-un-hash", PASSWORD) is False


async def test_dummy_verify_does_not_fail(hasher: Argon2PasswordHasher) -> None:
    await hasher.dummy_verify(PASSWORD)
    await hasher.dummy_verify(PASSWORD)


async def test_accepts_custom_parameters() -> None:
    """Los tests de integración usan parámetros mínimos para no tardar en cada registro."""
    fast = Argon2PasswordHasher(argon2.PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))

    password_hash = await fast.hash(PASSWORD)

    assert "m=8,t=1,p=1" in password_hash
    assert await fast.verify(password_hash, PASSWORD) is True
