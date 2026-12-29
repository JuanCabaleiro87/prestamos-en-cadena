"""RN-08 contra la base: qué cuenta como objetos en juego de un miembro en un grupo."""

from dataclasses import dataclass, replace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from prestamos.adapters.persistence.items import SqlAlchemyItemRepository
from prestamos.adapters.persistence.items_in_play import SqlAlchemyItemsInPlay
from prestamos.adapters.persistence.transfers import SqlAlchemyTransferRepository
from prestamos.domain.groups import Group
from prestamos.domain.items import Item, ItemState
from prestamos.domain.transfers import TransferStatus, request_transfer
from prestamos.domain.users import User
from tests.fakes import NOW
from tests.integration.persistence_helpers import (
    add_event,
    add_group,
    add_item,
    add_member,
    add_user,
)


@dataclass(frozen=True)
class Scene:
    group: Group
    other_group: Group
    lucia: User
    mati: User
    ana: User


@pytest.fixture
async def scene(session: AsyncSession) -> Scene:
    lucia, mati, ana = [await add_user(session, name) for name in ("lucia", "mati", "ana")]
    group = await add_group(session, "Juegos", lucia)
    other_group = await add_group(session, "Taller", lucia)
    for g in (group, other_group):
        for member in (mati, ana):
            await add_member(session, g, member)
    return Scene(group, other_group, lucia, mati, ana)


async def in_play(
    session: AsyncSession, scene: Scene, user: User, group: Group | None = None
) -> bool:
    return await SqlAlchemyItemsInPlay(session).has_items_in_play(
        (group or scene.group).id, user.id
    )


async def lend(session: AsyncSession, item: Item, owner: User, to: User) -> None:
    await add_event(session, item, owner, to)
    await SqlAlchemyItemRepository(session).update(replace(item, state=ItemState.LENT))


async def request(session: AsyncSession, item: Item, requester: User) -> None:
    items = SqlAlchemyItemRepository(session)
    current = await items.get(item.id)
    assert current is not None
    in_transfer, transfer = request_transfer(current, requester.id, transfer_id=item.id, now=NOW)
    await SqlAlchemyTransferRepository(session).add(transfer)
    await items.update(in_transfer)


async def test_nothing_in_play(session: AsyncSession, scene: Scene) -> None:
    await add_item(session, scene.mati, group=scene.group)

    assert await in_play(session, scene, scene.mati) is False


async def test_holding_an_item_of_another(session: AsyncSession, scene: Scene) -> None:
    item = await add_item(session, scene.lucia, group=scene.group)
    await lend(session, item, scene.lucia, scene.mati)

    assert await in_play(session, scene, scene.mati) is True
    assert await in_play(session, scene, scene.lucia) is True
    assert await in_play(session, scene, scene.ana) is False


async def test_own_item_in_transfer_and_its_requester(session: AsyncSession, scene: Scene) -> None:
    item = await add_item(session, scene.mati, group=scene.group)
    await request(session, item, scene.ana)

    assert await in_play(session, scene, scene.mati) is True
    assert await in_play(session, scene, scene.ana) is True
    assert await in_play(session, scene, scene.lucia) is False


async def test_finished_requests_do_not_count(session: AsyncSession, scene: Scene) -> None:
    item = await add_item(session, scene.mati, group=scene.group)
    await request(session, item, scene.ana)
    transfers = SqlAlchemyTransferRepository(session)
    transfer = await transfers.get(item.id)
    assert transfer is not None
    await transfers.update(replace(transfer, status=TransferStatus.CANCELLED))
    await SqlAlchemyItemRepository(session).update(replace(item, state=ItemState.AVAILABLE))

    assert await in_play(session, scene, scene.ana) is False
    assert await in_play(session, scene, scene.mati) is False


async def test_other_groups_do_not_count(session: AsyncSession, scene: Scene) -> None:
    item = await add_item(session, scene.lucia, group=scene.other_group)
    await lend(session, item, scene.lucia, scene.mati)

    assert await in_play(session, scene, scene.mati) is False
    assert await in_play(session, scene, scene.mati, scene.other_group) is True
