"""API de objetos: quién tiene cada objeto (RN-16) y el borrado lógico (RN-28)."""

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from prestamos.adapters.persistence.models import CustodyEventRecord
from prestamos.domain.items import ItemState
from tests.integration.people import Circle, create_item, lend, set_state


async def test_holder_everywhere_after_a_loan(circle: Circle, engine: AsyncEngine) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    mati = {"id": str(circle.mati.id), "username": "mati"}

    detail = (await circle.ana.client.get(f"/api/items/{item_id}")).json()
    [mine] = (await circle.lucia.client.get("/api/items")).json()
    [listed] = (await circle.ana.client.get(f"/api/groups/{circle.group_id}/items")).json()

    assert detail["holder"] == mine["holder"] == listed["holder"] == mati
    assert detail["owner"]["username"] == "lucia"


async def test_a_new_item_is_held_by_its_owner(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)

    detail = (await circle.lucia.client.get(f"/api/items/{item_id}")).json()

    assert detail["holder"] == {"id": str(circle.lucia.id), "username": "lucia"}


async def test_deleting_keeps_the_custody_chain(circle: Circle, engine: AsyncEngine) -> None:
    """La devolución llega en el cambio 5: acá el objeto vuelve a estar disponible directo
    en la base, después de un préstamo con su evento en la cadena."""
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, item_id, circle.lucia, circle.mati)
    await set_state(engine, item_id, ItemState.AVAILABLE)

    deleted = await circle.lucia.client.delete(f"/api/items/{item_id}")

    assert deleted.status_code == status.HTTP_204_NO_CONTENT
    assert (await circle.lucia.client.get(f"/api/items/{item_id}")).status_code == (
        status.HTTP_404_NOT_FOUND
    )
    assert (await circle.lucia.client.get("/api/items")).json() == []
    async with AsyncSession(engine) as session:
        events = await session.scalar(
            select(func.count())
            .select_from(CustodyEventRecord)
            .where(CustodyEventRecord.item_id == item_id)
        )
    assert events == 1
