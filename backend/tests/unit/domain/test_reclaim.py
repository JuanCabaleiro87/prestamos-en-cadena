"""El reclamo del dueño (RN-24, RN-24a, S-16)."""

from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from prestamos.domain.items import (
    AlreadyHoldingItemError,
    Item,
    ItemState,
    NotItemOwnerError,
)
from prestamos.domain.transfers import (
    ItemAlreadyReclaimedError,
    ItemReturningError,
    Transfer,
    TransferKind,
    TransferStatus,
    reclaim,
    request_transfer,
)

NOW = datetime(2026, 12, 29, 10, tzinfo=UTC)
OWNER = uuid4()
HOLDER = uuid4()
REQUESTER = uuid4()

LENT = Item(
    id=uuid4(),
    owner_id=OWNER,
    holder_id=HOLDER,
    group_id=uuid4(),
    name="Taladro",
    description=None,
    category="herramientas",
    image_url=None,
    requires_approval=True,
    state=ItemState.LENT,
    created_at=NOW,
)


def requested() -> tuple[Item, Transfer]:
    return request_transfer(LENT, REQUESTER, transfer_id=uuid4(), now=NOW)


def returning() -> tuple[Item, Transfer]:
    return LENT.start_transfer(), Transfer(
        id=uuid4(),
        item_id=LENT.id,
        requester_id=OWNER,
        holder_id=HOLDER,
        owner_id=OWNER,
        needs_owner_approval=False,
        status=TransferStatus.APPROVED,
        created_at=NOW,
        holder_approved_at=NOW,
        kind=TransferKind.RETURN,
    )


def test_reclaim_marks_a_lent_item() -> None:
    item, cancelled = reclaim(LENT, OWNER, None, now=NOW)

    assert item.reclaimed_at == NOW
    assert (item.state, item.holder_id) == (ItemState.LENT, HOLDER)
    assert cancelled is None


def test_reclaim_cancels_the_request_in_progress() -> None:
    in_transfer, transfer = requested()

    item, cancelled = reclaim(in_transfer, OWNER, transfer, now=NOW)

    assert cancelled is not None
    assert cancelled.status is TransferStatus.CANCELLED
    assert (cancelled.closed_by, cancelled.closed_at) == (OWNER, NOW)
    assert (item.state, item.holder_id, item.reclaimed) == (ItemState.LENT, HOLDER, True)


@pytest.mark.parametrize("user", [HOLDER, REQUESTER])
def test_only_the_owner_reclaims(user: UUID) -> None:
    with pytest.raises(NotItemOwnerError):
        reclaim(LENT, user, None, now=NOW)


def test_owner_cannot_reclaim_what_they_hold() -> None:
    available = replace(LENT, holder_id=OWNER, state=ItemState.AVAILABLE)

    with pytest.raises(AlreadyHoldingItemError):
        reclaim(available, OWNER, None, now=NOW)


def test_cannot_reclaim_twice() -> None:
    with pytest.raises(ItemAlreadyReclaimedError):
        reclaim(replace(LENT, reclaimed_at=NOW), OWNER, None, now=NOW)


def test_cannot_reclaim_an_item_on_its_way_back() -> None:
    in_transfer, transfer = returning()

    with pytest.raises(ItemReturningError):
        reclaim(in_transfer, OWNER, transfer, now=NOW)


def test_returning_and_reclaimed_says_it_is_on_its_way_back() -> None:
    in_transfer, transfer = returning()

    with pytest.raises(ItemReturningError):
        reclaim(replace(in_transfer, reclaimed_at=NOW), OWNER, transfer, now=NOW)
