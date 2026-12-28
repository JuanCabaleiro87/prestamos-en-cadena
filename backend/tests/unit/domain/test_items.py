"""Reglas del objeto: sus datos (RN-12, S-05)."""

import pytest

from prestamos.domain.items import (
    ITEM_DESCRIPTION_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ITEM_NAME_MIN_LENGTH,
    InvalidItemDescriptionError,
    InvalidItemNameError,
    normalize_item_description,
    normalize_item_name,
)


def test_item_name_is_trimmed() -> None:
    assert normalize_item_name("  Taladro percutor  ") == "Taladro percutor"


@pytest.mark.parametrize(
    "name",
    ["a" * ITEM_NAME_MIN_LENGTH, "a" * ITEM_NAME_MAX_LENGTH, "Catán: ciudades y caballeros"],
)
def test_valid_item_names(name: str) -> None:
    assert normalize_item_name(name) == name


@pytest.mark.parametrize(
    "name",
    ["a" * (ITEM_NAME_MIN_LENGTH - 1), "a" * (ITEM_NAME_MAX_LENGTH + 1), "     "],
)
def test_invalid_item_names(name: str) -> None:
    with pytest.raises(InvalidItemNameError):
        normalize_item_name(name)


def test_item_name_limits_follow_the_brief() -> None:
    assert (ITEM_NAME_MIN_LENGTH, ITEM_NAME_MAX_LENGTH) == (2, 60)
    assert ITEM_DESCRIPTION_MAX_LENGTH == 300


def test_item_description_is_trimmed() -> None:
    assert normalize_item_description("  Con mecha de 8 mm  ") == "Con mecha de 8 mm"


@pytest.mark.parametrize("description", [None, "", "    "])
def test_empty_item_description_is_none(description: str | None) -> None:
    assert normalize_item_description(description) is None


def test_item_description_at_the_limit() -> None:
    description = "a" * ITEM_DESCRIPTION_MAX_LENGTH
    assert normalize_item_description(description) == description


def test_item_description_too_long() -> None:
    with pytest.raises(InvalidItemDescriptionError):
        normalize_item_description("a" * (ITEM_DESCRIPTION_MAX_LENGTH + 1))
