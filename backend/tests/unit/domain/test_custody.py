"""La cadena de custodia del dueño: tramos y días (RN-27, RN-29)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from prestamos.domain.custody import CustodyEvent, CustodyStretch, custody_chain, days_between

CREATED = datetime(2026, 11, 1, 10, tzinfo=UTC)
OWNER, MATI, ANA = uuid4(), uuid4(), uuid4()


def event(origin: UUID, to: UUID, at: datetime) -> CustodyEvent:
    return CustodyEvent(
        id=uuid4(),
        item_id=uuid4(),
        transfer_id=uuid4(),
        from_user_id=origin,
        to_user_id=to,
        occurred_at=at,
    )


def test_less_than_a_day_is_zero() -> None:
    assert days_between(CREATED, CREATED + timedelta(hours=23, minutes=59)) == 0


def test_full_days_are_counted() -> None:
    assert days_between(CREATED, CREATED + timedelta(days=47, hours=5)) == 47


def test_without_events_the_owner_has_it_since_creation() -> None:
    assert custody_chain(OWNER, CREATED, []) == [
        CustodyStretch(holder_id=OWNER, since=CREATED, until=None)
    ]


def test_stretches_go_from_newest_to_oldest() -> None:
    lent, passed, returned = (CREATED + timedelta(days=n) for n in (3, 10, 20))
    events = [event(OWNER, MATI, lent), event(MATI, ANA, passed), event(ANA, OWNER, returned)]

    assert custody_chain(OWNER, CREATED, events) == [
        CustodyStretch(holder_id=OWNER, since=returned, until=None),
        CustodyStretch(holder_id=ANA, since=passed, until=returned),
        CustodyStretch(holder_id=MATI, since=lent, until=passed),
        CustodyStretch(holder_id=OWNER, since=CREATED, until=lent),
    ]
