"""El pedido y su máquina de estados (RN-19 a RN-23a, S-09)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from prestamos.domain.items import Item, ItemAlreadyRequestedError, ItemState, OwnItemRequestError
from prestamos.domain.transfers import (
    NotTransferParticipantActionError,
    Transfer,
    TransferAction,
    TransferAlreadyAnsweredError,
    TransferClosedError,
    TransferNotApprovedError,
    TransferNotPendingError,
    TransferStatus,
    request_transfer,
)

NOW = datetime(2026, 12, 29, 10, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)
OWNER = uuid4()
HOLDER = uuid4()
REQUESTER = uuid4()

ITEM = Item(
    id=uuid4(),
    owner_id=OWNER,
    holder_id=OWNER,
    group_id=uuid4(),
    name="Catán",
    description=None,
    category="juegos-de-mesa",
    image_url=None,
    requires_approval=True,
    state=ItemState.AVAILABLE,
    created_at=NOW,
)


def lent_item(*, requires_approval: bool = True) -> Item:
    return replace(
        ITEM, holder_id=HOLDER, state=ItemState.LENT, requires_approval=requires_approval
    )


def request(item: Item = ITEM, requester: UUID = REQUESTER) -> Transfer:
    _, transfer = request_transfer(item, requester, transfer_id=uuid4(), now=NOW)
    return transfer


def test_request_starts_a_pending_transfer_to_the_holder() -> None:
    item, transfer = request_transfer(ITEM, REQUESTER, transfer_id=uuid4(), now=NOW)

    assert item.state is ItemState.IN_TRANSFER
    assert transfer.status is TransferStatus.PENDING
    assert (transfer.item_id, transfer.requester_id) == (ITEM.id, REQUESTER)
    assert (transfer.holder_id, transfer.owner_id) == (OWNER, OWNER)
    assert transfer.created_at == NOW


def test_request_applies_the_item_rules() -> None:
    with pytest.raises(OwnItemRequestError):
        request(requester=OWNER)
    with pytest.raises(ItemAlreadyRequestedError):
        request(replace(ITEM, state=ItemState.IN_TRANSFER))


def test_request_in_chain_goes_to_the_holder() -> None:
    transfer = request(lent_item())

    assert transfer.holder_id == HOLDER
    assert transfer.owner_id == OWNER


def test_owner_approval_is_needed_only_in_chain_with_consultar() -> None:
    assert request(ITEM).needs_owner_approval is False
    assert request(lent_item(requires_approval=True)).needs_owner_approval is True
    assert request(lent_item(requires_approval=False)).needs_owner_approval is False


def test_owner_holding_the_item_approves_alone() -> None:
    approved = request().approve(OWNER, LATER)

    assert approved.status is TransferStatus.APPROVED
    assert approved.holder_approved_at == LATER


def test_holder_approves_alone_without_consultar() -> None:
    approved = request(lent_item(requires_approval=False)).approve(HOLDER, LATER)

    assert approved.status is TransferStatus.APPROVED


@pytest.mark.parametrize("order", [(OWNER, HOLDER), (HOLDER, OWNER)])
def test_both_approvals_in_any_order(order: tuple[UUID, UUID]) -> None:
    first, second = order

    halfway = request(lent_item()).approve(first, NOW)
    approved = halfway.approve(second, LATER)

    assert halfway.status is TransferStatus.PENDING
    assert approved.status is TransferStatus.APPROVED
    assert approved.holder_approved_at is not None
    assert approved.owner_approved_at is not None


def test_approving_twice() -> None:
    halfway = request(lent_item()).approve(OWNER, NOW)

    with pytest.raises(TransferAlreadyAnsweredError):
        halfway.approve(OWNER, LATER)


def test_approving_an_approved_transfer() -> None:
    approved = request(lent_item()).approve(OWNER, NOW).approve(HOLDER, NOW)

    with pytest.raises(TransferAlreadyAnsweredError):
        approved.approve(HOLDER, LATER)


def test_requester_cannot_approve() -> None:
    with pytest.raises(NotTransferParticipantActionError):
        request().approve(REQUESTER, LATER)


def test_owner_without_pending_approval_cannot_approve() -> None:
    with pytest.raises(NotTransferParticipantActionError):
        request(lent_item(requires_approval=False)).approve(OWNER, LATER)


def test_approving_a_closed_transfer() -> None:
    closed = replace(request(), status=TransferStatus.CANCELLED)

    with pytest.raises(TransferNotPendingError):
        closed.approve(OWNER, LATER)


@pytest.mark.parametrize("rejecter", [OWNER, HOLDER])
def test_any_pending_approver_can_reject(rejecter: UUID) -> None:
    rejected = request(lent_item()).reject(rejecter, LATER)

    assert rejected.status is TransferStatus.REJECTED
    assert (rejected.closed_by, rejected.closed_at) == (rejecter, LATER)


def test_who_already_approved_cannot_reject() -> None:
    halfway = request(lent_item()).approve(OWNER, NOW)

    with pytest.raises(TransferAlreadyAnsweredError):
        halfway.reject(OWNER, LATER)


def test_requester_cannot_reject() -> None:
    with pytest.raises(NotTransferParticipantActionError):
        request().reject(REQUESTER, LATER)


@pytest.mark.parametrize("canceller", [OWNER, HOLDER, REQUESTER])
def test_any_participant_can_cancel_a_pending_transfer(canceller: UUID) -> None:
    cancelled = request(lent_item()).cancel(canceller, LATER)

    assert cancelled.status is TransferStatus.CANCELLED
    assert (cancelled.closed_by, cancelled.closed_at) == (canceller, LATER)


def test_an_approved_transfer_can_be_cancelled() -> None:
    approved = request().approve(OWNER, NOW)

    assert approved.cancel(REQUESTER, LATER).status is TransferStatus.CANCELLED


def test_outsider_cannot_cancel() -> None:
    with pytest.raises(NotTransferParticipantActionError):
        request().cancel(uuid4(), LATER)


@pytest.mark.parametrize(
    "status", [TransferStatus.REJECTED, TransferStatus.CANCELLED, TransferStatus.COMPLETED]
)
def test_a_finished_transfer_cannot_be_cancelled(status: TransferStatus) -> None:
    with pytest.raises(TransferClosedError):
        replace(request(), status=status).cancel(OWNER, LATER)


def test_requester_confirms_an_approved_transfer() -> None:
    completed = request().approve(OWNER, NOW).confirm(REQUESTER, LATER)

    assert completed.status is TransferStatus.COMPLETED
    assert (completed.closed_by, completed.closed_at) == (REQUESTER, LATER)


def test_confirming_before_the_approvals() -> None:
    with pytest.raises(TransferNotApprovedError):
        request().confirm(REQUESTER, LATER)


def test_only_the_requester_confirms() -> None:
    approved = request().approve(OWNER, NOW)

    with pytest.raises(NotTransferParticipantActionError):
        approved.confirm(OWNER, LATER)


def test_forbidden_comes_before_conflict() -> None:
    closed = replace(request(), status=TransferStatus.COMPLETED)

    with pytest.raises(NotTransferParticipantActionError):
        closed.confirm(OWNER, LATER)
    with pytest.raises(TransferClosedError):
        closed.confirm(REQUESTER, LATER)


APPROVE, REJECT, CONFIRM, CANCEL = (
    TransferAction.APPROVE,
    TransferAction.REJECT,
    TransferAction.CONFIRM,
    TransferAction.CANCEL,
)


def test_actions_of_a_pending_request_to_the_owner() -> None:
    transfer = request()

    assert transfer.actions_for(OWNER) == (APPROVE, REJECT, CANCEL)
    assert transfer.actions_for(REQUESTER) == (CANCEL,)
    assert transfer.actions_for(uuid4()) == ()


def test_actions_of_a_chain_request_with_consultar() -> None:
    halfway = request(lent_item()).approve(HOLDER, NOW)

    assert halfway.actions_for(HOLDER) == (CANCEL,)
    assert halfway.actions_for(OWNER) == (APPROVE, REJECT, CANCEL)


def test_owner_without_pending_approval_can_only_cancel() -> None:
    transfer = request(lent_item(requires_approval=False))

    assert transfer.actions_for(OWNER) == (CANCEL,)
    assert transfer.actions_for(HOLDER) == (APPROVE, REJECT, CANCEL)


def test_actions_of_an_approved_transfer() -> None:
    approved = request().approve(OWNER, NOW)

    assert approved.actions_for(REQUESTER) == (CONFIRM, CANCEL)
    assert approved.actions_for(OWNER) == (CANCEL,)


@pytest.mark.parametrize(
    "status", [TransferStatus.REJECTED, TransferStatus.CANCELLED, TransferStatus.COMPLETED]
)
def test_a_finished_transfer_has_no_actions(status: TransferStatus) -> None:
    closed = replace(request(), status=status)

    assert all(closed.actions_for(user) == () for user in (OWNER, REQUESTER))
