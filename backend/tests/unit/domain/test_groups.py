"""Reglas del grupo: nombre y descripción (RN-03) y quién puede dejarlo (RN-08, RN-08a)."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from prestamos.domain.groups import (
    GROUP_DESCRIPTION_MAX_LENGTH,
    GROUP_NAME_MAX_LENGTH,
    GROUP_NAME_MIN_LENGTH,
    AdminCannotLeaveError,
    Group,
    InvalidGroupDescriptionError,
    InvalidGroupNameError,
    MemberHasItemsInPlayError,
    ensure_can_leave,
    ensure_nothing_in_play,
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


ADMIN_ID = UUID("01940000-0000-7000-8000-000000000001")
MEMBER_ID = UUID("01940000-0000-7000-8000-000000000002")
GROUP = Group(
    id=UUID("01940000-0000-7000-8000-0000000000aa"),
    name="Taller",
    description=None,
    admin_id=ADMIN_ID,
    created_at=datetime(2026, 12, 26, tzinfo=UTC),
)


def test_member_can_leave() -> None:
    ensure_can_leave(GROUP, MEMBER_ID)


def test_admin_cannot_leave_their_group() -> None:
    with pytest.raises(AdminCannotLeaveError):
        ensure_can_leave(GROUP, ADMIN_ID)


def test_nothing_in_play_allows_leaving() -> None:
    ensure_nothing_in_play(has_items_in_play=False)


def test_items_in_play_block_leaving() -> None:
    with pytest.raises(MemberHasItemsInPlayError):
        ensure_nothing_in_play(has_items_in_play=True)
