"""API de la cadena de custodia del dueño (RN-27, RN-29, RN-29a)."""

from datetime import UTC, datetime, timedelta
from typing import TypedDict, cast
from uuid import UUID

from fastapi import FastAPI, status
from sqlalchemy.ext.asyncio import AsyncEngine

from prestamos.adapters.http.dependencies import get_clock
from tests.fakes import FixedClock
from tests.integration.people import Circle, Person, SignUp, create_item, lend

TODAY = datetime.now(UTC).replace(microsecond=0)


class Stretch(TypedDict):
    holder: dict[str, str]
    since: str
    until: str | None
    days: int


def fixed_clock(app: FastAPI) -> FixedClock:
    clock = FixedClock(TODAY)
    app.dependency_overrides[get_clock] = lambda: clock
    return clock


async def created_days_ago(clock: FixedClock, person: Person, days: int, group: UUID) -> UUID:
    """Crea el objeto con el reloj atrasado, así tiene historia sin adelantar el reloj
    (adelantarlo vencería las sesiones)."""
    clock.current = TODAY - timedelta(days=days)
    item_id = await create_item(person, "Taladro", group)
    clock.current = TODAY
    return item_id


async def chain(person: Person, item_id: UUID) -> list[Stretch]:
    response = await person.client.get(f"/api/items/{item_id}/custody")
    assert response.status_code == status.HTTP_200_OK, response.text
    return cast(list[Stretch], response.json())


async def test_a_new_item_has_one_open_stretch(app: FastAPI, circle: Circle) -> None:
    clock = fixed_clock(app)
    item_id = await created_days_ago(clock, circle.lucia, 3, circle.group_id)

    [stretch] = await chain(circle.lucia, item_id)

    assert stretch["holder"] == {"id": str(circle.lucia.id), "username": "lucia"}
    assert (stretch["until"], stretch["days"]) == (None, 3)


async def test_the_chain_of_an_item_passed_around(
    app: FastAPI, circle: Circle, engine: AsyncEngine
) -> None:
    clock = fixed_clock(app)
    item_id = await created_days_ago(clock, circle.lucia, 60, circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati, at=TODAY - timedelta(days=57))
    await lend(engine, item_id, circle.mati, circle.ana, at=TODAY - timedelta(days=47, hours=5))

    stretches = await chain(circle.lucia, item_id)

    assert [(s["holder"]["username"], s["days"]) for s in stretches] == [
        ("ana", 47),
        ("mati", 9),
        ("lucia", 3),
    ]
    assert stretches[0]["until"] is None
    assert stretches[1]["until"] == stretches[0]["since"]


async def test_only_the_owner_sees_the_chain(
    circle: Circle, engine: AsyncEngine, sign_up: SignUp
) -> None:
    item_id = await create_item(circle.mati, "Taladro", circle.group_id)
    await lend(engine, item_id, circle.mati, circle.ana)
    outsider = await sign_up("pedro")

    responses = [
        await person.client.get(f"/api/items/{item_id}/custody")
        for person in (circle.ana, circle.lucia, outsider)
    ]

    assert [r.status_code for r in responses] == [403, 403, 404]


async def test_the_owner_sees_how_many_days_it_has_been_away(
    app: FastAPI, circle: Circle, engine: AsyncEngine
) -> None:
    fixed_clock(app)
    lent = await create_item(circle.lucia, "Taladro", circle.group_id)
    at_home = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, lent, circle.lucia, circle.mati, at=TODAY - timedelta(days=12, hours=3))

    detail = (await circle.lucia.client.get(f"/api/items/{lent}")).json()
    mine = {item["id"]: item for item in (await circle.lucia.client.get("/api/items")).json()}
    for_mati = (await circle.mati.client.get(f"/api/items/{lent}")).json()

    assert detail["held_days"] == 12
    assert (mine[str(lent)]["held_days"], mine[str(at_home)]["held_days"]) == (12, None)
    assert for_mati["held_days"] is None
