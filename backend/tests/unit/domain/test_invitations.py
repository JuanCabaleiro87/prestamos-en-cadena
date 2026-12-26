"""Máquina de estados de la invitación (RN-06)."""

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID

import pytest

from prestamos.domain.invitations import (
    Invitation,
    InvitationNotPendingError,
    InvitationStatus,
)

CREATED = datetime(2026, 12, 26, 10, tzinfo=UTC)
RESPONDED = datetime(2026, 12, 26, 11, tzinfo=UTC)

PENDING = Invitation(
    id=UUID("01940000-0000-7000-8000-0000000000c1"),
    group_id=UUID("01940000-0000-7000-8000-0000000000aa"),
    invitee_id=UUID("01940000-0000-7000-8000-000000000002"),
    invited_by=UUID("01940000-0000-7000-8000-000000000001"),
    status=InvitationStatus.PENDING,
    created_at=CREATED,
    responded_at=None,
)

type Transition = Callable[[Invitation, datetime], Invitation]

TRANSITIONS: list[tuple[Transition, InvitationStatus]] = [
    (Invitation.accept, InvitationStatus.ACCEPTED),
    (Invitation.reject, InvitationStatus.REJECTED),
    (Invitation.cancel, InvitationStatus.CANCELLED),
]


@pytest.mark.parametrize(("transition", "expected"), TRANSITIONS)
def test_pending_invitation_moves_to_its_final_status(
    transition: Transition, expected: InvitationStatus
) -> None:
    resolved = transition(PENDING, RESPONDED)

    assert resolved.status == expected
    assert resolved.responded_at == RESPONDED
    assert resolved.id == PENDING.id


@pytest.mark.parametrize(("transition", "_"), TRANSITIONS)
def test_original_invitation_does_not_change(transition: Transition, _: InvitationStatus) -> None:
    transition(PENDING, RESPONDED)

    assert PENDING.status == InvitationStatus.PENDING
    assert PENDING.responded_at is None


@pytest.mark.parametrize("final_status", [s for s in InvitationStatus if s.is_final])
@pytest.mark.parametrize(("transition", "_"), TRANSITIONS)
def test_final_statuses_are_final(
    final_status: InvitationStatus, transition: Transition, _: InvitationStatus
) -> None:
    resolved = replace(PENDING, status=final_status, responded_at=RESPONDED)

    with pytest.raises(InvitationNotPendingError):
        transition(resolved, RESPONDED)


def test_only_pending_is_not_final() -> None:
    assert [s for s in InvitationStatus if not s.is_final] == [InvitationStatus.PENDING]
