"""Qué puede hacer cada usuario con un objeto: pedirlo, devolverlo o reclamarlo."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from prestamos.domain.items import Item, ItemAction, ItemState

NOW = datetime(2026, 12, 29, 10, tzinfo=UTC)
OWNER = uuid4()
HOLDER = uuid4()
OTHER = uuid4()

AVAILABLE = Item(
    id=uuid4(),
    owner_id=OWNER,
    holder_id=OWNER,
    group_id=uuid4(),
    name="Taladro",
    description=None,
    category="herramientas",
    image_url=None,
    requires_approval=True,
    state=ItemState.AVAILABLE,
    created_at=NOW,
)
LENT = replace(AVAILABLE, holder_id=HOLDER, state=ItemState.LENT)
REQUESTED = replace(LENT, state=ItemState.IN_TRANSFER)
RECLAIMED = replace(LENT, reclaimed_at=NOW)
RETURNING = replace(REQUESTED, returning=True)


def test_available_item() -> None:
    assert AVAILABLE.actions_for(OWNER) == ()
    assert AVAILABLE.actions_for(OTHER) == (ItemAction.REQUEST,)


def test_lent_item() -> None:
    assert LENT.actions_for(OWNER) == (ItemAction.RECLAIM,)
    assert LENT.actions_for(HOLDER) == (ItemAction.RETURN,)
    assert LENT.actions_for(OTHER) == (ItemAction.REQUEST,)


def test_requested_item_can_still_be_returned_or_reclaimed() -> None:
    assert REQUESTED.actions_for(OWNER) == (ItemAction.RECLAIM,)
    assert REQUESTED.actions_for(HOLDER) == (ItemAction.RETURN,)
    assert REQUESTED.actions_for(OTHER) == ()


def test_reclaimed_item_can_only_be_returned() -> None:
    assert RECLAIMED.actions_for(OWNER) == ()
    assert RECLAIMED.actions_for(HOLDER) == (ItemAction.RETURN,)
    assert RECLAIMED.actions_for(OTHER) == ()


def test_returning_item_has_no_actions() -> None:
    for user in (OWNER, HOLDER, OTHER):
        assert RETURNING.actions_for(user) == ()
