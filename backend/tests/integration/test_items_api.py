"""API de objetos: categorías y crear un objeto (RN-09, RN-10, RN-12, S-02 a S-05)."""

from uuid import uuid4

import pytest
from fastapi import status

from tests.integration.people import Person, SignUp, create_group


@pytest.fixture
async def mati(sign_up: SignUp) -> Person:
    return await sign_up("mati")


@pytest.fixture
async def lucia(sign_up: SignUp) -> Person:
    return await sign_up("lucia")


async def test_categories_in_order(mati: Person) -> None:
    response = await mati.client.get("/api/categories")

    assert response.status_code == status.HTTP_200_OK
    categories = response.json()
    assert len(categories) == 12
    assert categories[0] == {"slug": "libros", "name": "Libros"}
    assert categories[-1] == {"slug": "otra", "name": "Otra"}


async def test_create_item_with_defaults(mati: Person) -> None:
    response = await mati.client.post(
        "/api/items", json={"name": " Taladro percutor ", "category": "herramientas"}
    )

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["name"] == "Taladro percutor"
    assert body["category"] == {"slug": "herramientas", "name": "Herramientas"}
    assert body["requires_approval"] is True
    assert body["state"] == "available"
    assert body["group"] is None
    assert body["owner"] == {"id": str(mati.id), "username": "mati"}
    assert body["description"] is None
    assert body["image_url"] is None


async def test_create_item_with_every_field(mati: Person) -> None:
    group_id = await create_group(mati, "Taller")

    response = await mati.client.post(
        "/api/items",
        json={
            "name": "Taladro",
            "description": "  Con mecha de 8 mm ",
            "category": "herramientas",
            "image_url": "https://example.com/taladro.jpg",
            "requires_approval": False,
            "group_id": str(group_id),
        },
    )

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["description"] == "Con mecha de 8 mm"
    assert body["image_url"] == "https://example.com/taladro.jpg"
    assert body["requires_approval"] is False
    assert body["group"] == {"id": str(group_id), "name": "Taller"}


async def test_blank_description_and_image_are_none(mati: Person) -> None:
    response = await mati.client.post(
        "/api/items",
        json={"name": "Taladro", "category": "otra", "description": "   ", "image_url": ""},
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert (response.json()["description"], response.json()["image_url"]) == (None, None)


async def test_group_of_others_is_not_found(mati: Person, lucia: Person) -> None:
    foreign = await create_group(lucia, "De lucia")

    for group_id in (foreign, uuid4()):
        response = await mati.client.post(
            "/api/items",
            json={"name": "Taladro", "category": "otra", "group_id": str(group_id)},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    assert (await mati.client.get("/api/items")).json() == []


@pytest.mark.parametrize(
    "body",
    [
        {"name": "a", "category": "otra"},
        {"name": " a ", "category": "otra"},
        {"name": "a" * 61, "category": "otra"},
        {"name": "Taladro", "category": "otra", "description": "a" * 301},
        {"name": "Taladro", "category": "naves"},
        {"name": "Taladro", "category": "otra", "image_url": "ftp://example.com/a.jpg"},
        {"name": "Taladro", "category": "otra", "image_url": "javascript:alert(1)"},
        {"name": "Taladro", "category": "otra", "image_url": "https://x.com/" + "a" * 500},
        {"name": "Taladro", "category": "otra", "extra": True},
        {"name": "Taladro"},
    ],
)
async def test_invalid_item_is_not_created(mati: Person, body: dict[str, object]) -> None:
    response = await mati.client.post("/api/items", json=body)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    # El 422 nunca repite lo recibido (la clave `input` del 422 estándar de FastAPI).
    assert '"input"' not in response.text
    assert (await mati.client.get("/api/items")).json() == []
