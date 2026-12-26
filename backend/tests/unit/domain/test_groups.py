"""Reglas del nombre y la descripción de un grupo (RN-03)."""

import pytest

from prestamos.domain.groups import (
    GROUP_DESCRIPTION_MAX_LENGTH,
    GROUP_NAME_MAX_LENGTH,
    GROUP_NAME_MIN_LENGTH,
    InvalidGroupDescriptionError,
    InvalidGroupNameError,
    normalize_group_description,
    normalize_group_name,
)


def test_group_name_is_trimmed() -> None:
    assert normalize_group_name("  Los del taller  ") == "Los del taller"


@pytest.mark.parametrize(
    "name",
    ["a" * GROUP_NAME_MIN_LENGTH, "a" * GROUP_NAME_MAX_LENGTH, "Biblioteca de Ñuñoa"],
)
def test_valid_group_names(name: str) -> None:
    assert normalize_group_name(name) == name


@pytest.mark.parametrize(
    "name",
    [
        "a" * (GROUP_NAME_MIN_LENGTH - 1),
        "a" * (GROUP_NAME_MAX_LENGTH + 1),
        "   ",
        # Los espacios no cuentan: quedan 2 caracteres.
        "  ab  ",
        "",
    ],
)
def test_invalid_group_names(name: str) -> None:
    with pytest.raises(InvalidGroupNameError):
        normalize_group_name(name)


def test_description_is_trimmed() -> None:
    assert normalize_group_description("  Herramientas del barrio ") == "Herramientas del barrio"


@pytest.mark.parametrize("description", [None, "", "   "])
def test_empty_description_is_none(description: str | None) -> None:
    assert normalize_group_description(description) is None


def test_description_at_the_limit() -> None:
    description = "a" * GROUP_DESCRIPTION_MAX_LENGTH
    assert normalize_group_description(description) == description


def test_description_too_long() -> None:
    with pytest.raises(InvalidGroupDescriptionError):
        normalize_group_description("a" * (GROUP_DESCRIPTION_MAX_LENGTH + 1))
