"""La devolución al dueño (RN-25, RN-26)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from prestamos.domain.items import (
    AlreadyHoldingItemError,
    Item,
    ItemState,
    NotItemHolderError,
)
from prestamos.domain.transfers import (
    ItemReturningError,
    NotTransferParticipantActionError,
    TransferAction,
    TransferKind,
    TransferStatus,
    request_transfer,
    return_item,
)

NOW = datetime(2026, 12, 29, 10, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)
OWNER = uuid4()
HOLDER = uuid4()
OTHER = uuid4()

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


def test_kinds() -> None:
    assert {kind.value for kind in TransferKind} == {"request", "return"}


def test_requests_are_of_kind_request() -> None:
    _, transfer = request_transfer(LENT, OTHER, transfer_id=uuid4(), now=NOW)

    assert transfer.kind is TransferKind.REQUEST


def test_return_starts_an_approved_transfer_to_the_owner() -> None:
    transfer_id = uuid4()

    item, cancelled, transfer = return_item(LENT, HOLDER, None, transfer_id=transfer_id, now=NOW)

    assert item.state is ItemState.IN_TRANSFER
    assert item.holder_id == HOLDER
    assert cancelled is None
    assert transfer.id == transfer_id
    assert transfer.kind is TransferKind.RETURN
    assert transfer.status is TransferStatus.APPROVED
    assert (transfer.requester_id, transfer.holder_id, transfer.owner_id) == (
        OWNER,
        HOLDER,
        OWNER,
    )
    assert transfer.needs_owner_approval is False
    assert transfer.holder_approved_at == NOW


def test_return_cancels_the_request_in_progress() -> None:
    in_transfer, request = request_transfer(LENT, OTHER, transfer_id=uuid4(), now=NOW)

    item, cancelled, transfer = return_item(
        in_transfer, HOLDER, request, transfer_id=uuid4(), now=LATER
    )

    assert cancelled is not None
    assert cancelled.status is TransferStatus.CANCELLED
    assert (cancelled.closed_by, cancelled.closed_at) == (HOLDER, LATER)
    assert item.state is ItemState.IN_TRANSFER
    assert transfer.kind is TransferKind.RETURN


def test_reclaimed_item_can_be_returned() -> None:
    item, _, _ = return_item(
        replace(LENT, reclaimed_at=NOW), HOLDER, None, transfer_id=uuid4(), now=NOW
    )

    assert item.reclaimed is True


@pytest.mark.parametrize("user", [OWNER, OTHER])
def test_only_the_holder_returns(user: UUID) -> None:
    with pytest.raises(NotItemHolderError):
        return_item(LENT, user, None, transfer_id=uuid4(), now=NOW)


def test_owner_holding_it_has_nothing_to_return() -> None:
    available = replace(LENT, holder_id=OWNER, state=ItemState.AVAILABLE)

    with pytest.raises(AlreadyHoldingItemError):
        return_item(available, OWNER, None, transfer_id=uuid4(), now=NOW)


def test_cannot_return_twice() -> None:
    in_transfer, _, transfer = return_item(LENT, HOLDER, None, transfer_id=uuid4(), now=NOW)

    with pytest.raises(ItemReturningError):
        return_item(in_transfer, HOLDER, transfer, transfer_id=uuid4(), now=LATER)


def test_owner_confirms_and_both_cancel_a_return() -> None:
    _, _, transfer = return_item(LENT, HOLDER, None, transfer_id=uuid4(), now=NOW)

    assert transfer.actions_for(OWNER) == (TransferAction.CONFIRM, TransferAction.CANCEL)
    assert transfer.actions_for(HOLDER) == (TransferAction.CANCEL,)
    assert transfer.confirm(OWNER, LATER).status is TransferStatus.COMPLETED
    assert transfer.cancel(HOLDER, LATER).status is TransferStatus.CANCELLED
    with pytest.raises(NotTransferParticipantActionError):
        transfer.confirm(HOLDER, LATER)
