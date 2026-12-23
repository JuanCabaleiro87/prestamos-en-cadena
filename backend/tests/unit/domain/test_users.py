"""Reglas del nombre de usuario y de la contraseña (RN-01)."""

import pytest

from prestamos.domain.users import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
    InvalidPasswordError,
    InvalidUsernameError,
    normalize_username,
    validate_password,
)


def test_username_is_stored_in_lowercase() -> None:
    assert normalize_username("Mati_Taladro") == "mati_taladro"


@pytest.mark.parametrize(
    "username",
    ["a" * USERNAME_MIN_LENGTH, "a" * USERNAME_MAX_LENGTH, "juan_99", "___", "123"],
)
def test_valid_usernames(username: str) -> None:
    assert normalize_username(username) == username.lower()


@pytest.mark.parametrize(
    "username",
    [
        "a" * (USERNAME_MIN_LENGTH - 1),
        "a" * (USERNAME_MAX_LENGTH + 1),
        "juan perez",
        "juan-99",
        "josé",
        " juan",
        "juan\n",
        "",
    ],
)
def test_invalid_usernames(username: str) -> None:
    with pytest.raises(InvalidUsernameError):
        normalize_username(username)


@pytest.mark.parametrize(
    "password",
    ["a" * PASSWORD_MIN_LENGTH, "a" * PASSWORD_MAX_LENGTH, "con espacios y ñ"],
)
def test_valid_passwords(password: str) -> None:
    validate_password(password)


@pytest.mark.parametrize(
    "password",
    ["a" * (PASSWORD_MIN_LENGTH - 1), "a" * (PASSWORD_MAX_LENGTH + 1), ""],
)
def test_invalid_passwords(password: str) -> None:
    with pytest.raises(InvalidPasswordError):
        validate_password(password)
