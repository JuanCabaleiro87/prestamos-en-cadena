"""Las acciones y la marca de reclamado en los listados de objetos, y el tipo de pedido."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncEngine

from tests.integration.people import Circle, Person, create_item, lend


async def listed(person: Person, url: str, item_id: UUID) -> dict[str, object]:
    items = (await person.client.get(url)).json()
    return next(item for item in items if item["id"] == str(item_id))


async def test_listings_carry_actions_and_the_reclaim(circle: Circle, engine: AsyncEngine) -> None:
    lent_item = await create_item(circle.lucia, "Taladro", circle.group_id)
    available_item = await create_item(circle.lucia, "Catán", circle.group_id)
    await lend(engine, lent_item, circle.lucia, circle.mati)
    await circle.lucia.client.post(f"/api/items/{lent_item}/reclaim")
    group_url = f"/api/groups/{circle.group_id}/items"

    mine = await listed(circle.lucia, "/api/items", lent_item)
    for_mati = await listed(circle.mati, group_url, lent_item)
    for_ana = await listed(circle.ana, group_url, lent_item)
    available_for_ana = await listed(circle.ana, group_url, available_item)

    assert (mine["reclaimed"], mine["actions"]) == (True, [])
    assert (for_mati["reclaimed"], for_mati["actions"]) == (True, ["return"])
    assert for_ana["actions"] == []
    assert (available_for_ana["reclaimed"], available_for_ana["actions"]) == (False, ["request"])


async def test_a_request_is_of_kind_request(circle: Circle) -> None:
    item_id = await create_item(circle.lucia, "Catán", circle.group_id)

    response = await circle.mati.client.post(f"/api/items/{item_id}/transfers")

    assert response.json()["kind"] == "request"
