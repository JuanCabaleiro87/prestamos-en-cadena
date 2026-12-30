"""Reglas del objeto: sus datos (RN-12, S-05) y cuándo lo tiene su dueño (RN-11)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from prestamos.domain.items import (
    IMAGE_URL_MAX_LENGTH,
    ITEM_DESCRIPTION_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ITEM_NAME_MIN_LENGTH,
    AlreadyHoldingItemError,
    InvalidImageUrlError,
    InvalidItemDescriptionError,
    InvalidItemNameError,
    Item,
    ItemAlreadyRequestedError,
    ItemNotInTransferError,
    ItemNotWithOwnerError,
    ItemReclaimedError,
    ItemState,
    OwnItemRequestError,
    ensure_requestable,
    ensure_with_owner,
    normalize_image_url,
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


@pytest.mark.parametrize("url", [None, "", "   "])
def test_empty_image_url_is_none(url: str | None) -> None:
    assert normalize_image_url(url) is None


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/taladro.jpg",
        "http://fotos.example.com/a?b=1",
        "HTTPS://Example.com/x.png",
    ],
)
def test_valid_image_urls(url: str) -> None:
    assert normalize_image_url(f"  {url}  ") == url


def test_image_url_at_the_limit() -> None:
    base = "https://example.com/"
    url = base + "a" * (IMAGE_URL_MAX_LENGTH - len(base))
    assert normalize_image_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "example.com/taladro.jpg",
        "ftp://example.com/taladro.jpg",
        "javascript:alert(1)",
        "data:image/png;base64,AAAA",
        "https://",
        "https:///solo-ruta.jpg",
        "https://example.com/" + "a" * IMAGE_URL_MAX_LENGTH,
    ],
)
def test_invalid_image_urls(url: str) -> None:
    with pytest.raises(InvalidImageUrlError):
        normalize_image_url(url)


OWNER_ID = uuid4()
AVAILABLE_ITEM = Item(
    id=uuid4(),
    owner_id=OWNER_ID,
    holder_id=OWNER_ID,
    group_id=None,
    name="Taladro percutor",
    description=None,
    category="herramientas",
    image_url=None,
    requires_approval=True,
    state=ItemState.AVAILABLE,
    created_at=datetime(2026, 12, 28, tzinfo=UTC),
)


def test_states_follow_the_brief() -> None:
    assert {state.value for state in ItemState} == {"available", "lent", "in_transfer"}


def test_available_item_is_with_its_owner() -> None:
    ensure_with_owner(AVAILABLE_ITEM)


@pytest.mark.parametrize("state", [ItemState.LENT, ItemState.IN_TRANSFER])
def test_item_away_from_its_owner(state: ItemState) -> None:
    with pytest.raises(ItemNotWithOwnerError):
        ensure_with_owner(replace(AVAILABLE_ITEM, state=state))


def lent_to(holder_id: UUID) -> Item:
    return replace(AVAILABLE_ITEM, holder_id=holder_id, state=ItemState.LENT)


def test_available_item_can_be_requested() -> None:
    ensure_requestable(AVAILABLE_ITEM, uuid4())


def test_lent_item_can_be_requested_by_a_third_person() -> None:
    ensure_requestable(lent_to(uuid4()), uuid4())


def test_own_item_cannot_be_requested() -> None:
    with pytest.raises(OwnItemRequestError):
        ensure_requestable(AVAILABLE_ITEM, OWNER_ID)


def test_own_item_in_transfer_says_it_is_yours() -> None:
    with pytest.raises(OwnItemRequestError):
        ensure_requestable(replace(AVAILABLE_ITEM, state=ItemState.IN_TRANSFER), OWNER_ID)


def test_item_you_already_hold_cannot_be_requested() -> None:
    holder = uuid4()

    with pytest.raises(AlreadyHoldingItemError):
        ensure_requestable(lent_to(holder), holder)


def test_item_in_transfer_cannot_be_requested() -> None:
    with pytest.raises(ItemAlreadyRequestedError):
        ensure_requestable(replace(AVAILABLE_ITEM, state=ItemState.IN_TRANSFER), uuid4())


@pytest.mark.parametrize("item", [AVAILABLE_ITEM, lent_to(uuid4())])
def test_request_puts_item_in_transfer(item: Item) -> None:
    in_transfer = item.start_transfer()

    assert in_transfer.state is ItemState.IN_TRANSFER
    assert in_transfer.holder_id == item.holder_id


def test_item_in_transfer_cannot_start_another() -> None:
    with pytest.raises(ItemAlreadyRequestedError):
        replace(AVAILABLE_ITEM, state=ItemState.IN_TRANSFER).start_transfer()


def test_ended_transfer_returns_to_available_with_the_owner() -> None:
    assert AVAILABLE_ITEM.start_transfer().end_transfer().state is ItemState.AVAILABLE


def test_ended_transfer_returns_to_lent_with_another_holder() -> None:
    holder = uuid4()

    ended = lent_to(holder).start_transfer().end_transfer()

    assert ended.state is ItemState.LENT
    assert ended.holder_id == holder


def test_ending_requires_a_transfer() -> None:
    with pytest.raises(ItemNotInTransferError):
        AVAILABLE_ITEM.end_transfer()


def test_hand_over_changes_the_holder_and_lends_it() -> None:
    receiver = uuid4()

    handed = AVAILABLE_ITEM.start_transfer().hand_over(receiver)

    assert handed.holder_id == receiver
    assert handed.state is ItemState.LENT
    assert handed.owner_id == OWNER_ID


def test_hand_over_requires_a_transfer() -> None:
    with pytest.raises(ItemNotInTransferError):
        AVAILABLE_ITEM.hand_over(uuid4())


RECLAIMED_AT = datetime(2026, 12, 29, 12, tzinfo=UTC)


def reclaimed_lent_to(holder_id: UUID) -> Item:
    return replace(lent_to(holder_id), reclaimed_at=RECLAIMED_AT)


def test_new_item_is_not_reclaimed() -> None:
    assert AVAILABLE_ITEM.reclaimed is False
    assert reclaimed_lent_to(uuid4()).reclaimed is True


def test_hand_over_to_the_owner_makes_it_available_again() -> None:
    returned = reclaimed_lent_to(uuid4()).start_transfer().hand_over(OWNER_ID)

    assert returned.holder_id == OWNER_ID
    assert returned.state is ItemState.AVAILABLE
    assert returned.reclaimed is False


def test_hand_over_to_another_keeps_the_reclaim() -> None:
    receiver = uuid4()

    handed = reclaimed_lent_to(uuid4()).start_transfer().hand_over(receiver)

    assert handed.state is ItemState.LENT
    assert handed.reclaimed_at == RECLAIMED_AT


def test_ended_transfer_keeps_the_reclaim() -> None:
    ended = reclaimed_lent_to(uuid4()).start_transfer().end_transfer()

    assert ended.state is ItemState.LENT
    assert ended.reclaimed_at == RECLAIMED_AT


def test_reclaimed_item_cannot_be_requested() -> None:
    with pytest.raises(ItemReclaimedError):
        ensure_requestable(reclaimed_lent_to(uuid4()), uuid4())


def test_reclaimed_item_you_hold_says_you_hold_it() -> None:
    holder = uuid4()

    with pytest.raises(AlreadyHoldingItemError):
        ensure_requestable(reclaimed_lent_to(holder), holder)


def test_never_handed_over_is_held_since_creation() -> None:
    assert AVAILABLE_ITEM.held_since == AVAILABLE_ITEM.created_at


def test_held_since_the_last_handover() -> None:
    handed = replace(lent_to(uuid4()), last_handover_at=RECLAIMED_AT)

    assert handed.held_since == RECLAIMED_AT


def test_the_owner_sees_the_days_it_has_been_away() -> None:
    holder = uuid4()
    lent = replace(lent_to(holder), last_handover_at=RECLAIMED_AT)

    assert lent.held_days_for(OWNER_ID, RECLAIMED_AT + timedelta(days=12, hours=3)) == 12
    assert lent.held_days_for(holder, RECLAIMED_AT + timedelta(days=12)) is None


def test_no_counter_while_the_owner_has_it() -> None:
    assert AVAILABLE_ITEM.held_days_for(OWNER_ID, RECLAIMED_AT) is None
