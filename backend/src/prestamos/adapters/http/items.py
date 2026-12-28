"""Routers de categorías y objetos.

Como en el resto de la API, los endpoints solo traducen HTTP: las reglas viven en los
casos de uso y en el dominio.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from prestamos.adapters.http.dependencies import (
    Categories,
    CurrentUser,
    Items,
    ItemsPorts,
    MemberGroup,
    VisibleItem,
)
from prestamos.adapters.http.errors import error_responses
from prestamos.adapters.persistence.models import CATEGORY_SLUG_MAX_LENGTH
from prestamos.application.items import (
    NewItem,
    create_item,
    list_categories,
    list_group_items,
    list_my_items,
    view_item,
)
from prestamos.domain.items import (
    IMAGE_URL_MAX_LENGTH,
    ITEM_DESCRIPTION_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ITEM_NAME_MIN_LENGTH,
    Category,
    ItemState,
)
from prestamos.ports.items import ItemView

categories_router = APIRouter(prefix="/categories", tags=["objetos"])
router = APIRouter(prefix="/items", tags=["objetos"])
group_items_router = APIRouter(prefix="/groups/{group_id}/items", tags=["objetos"])

INVALID_ITEM = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: "Nombre, descripción, categoría o imagen inválidos."
}
GROUP_NOT_FOUND = {status.HTTP_404_NOT_FOUND: "El grupo no existe, o no sos miembro."}
ITEM_NOT_FOUND = {status.HTTP_404_NOT_FOUND: "El objeto no existe, o no lo podés ver."}


class CreateItemRequest(BaseModel):
    """`requires_approval` es `consultar` (RN-12): verdadero si no se indica (S-02)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=ITEM_NAME_MIN_LENGTH, max_length=ITEM_NAME_MAX_LENGTH, examples=["Taladro"]
    )
    description: str | None = Field(
        default=None, max_length=ITEM_DESCRIPTION_MAX_LENGTH, examples=["Con mecha de 8 mm"]
    )
    category: str = Field(max_length=CATEGORY_SLUG_MAX_LENGTH, examples=["herramientas"])
    image_url: str | None = Field(
        default=None, max_length=IMAGE_URL_MAX_LENGTH, examples=["https://example.com/a.jpg"]
    )
    requires_approval: bool = True
    group_id: UUID | None = None


class CategoryResponse(BaseModel):
    slug: str
    name: str

    @classmethod
    def from_category(cls, category: Category) -> CategoryResponse:
        return cls(slug=category.slug, name=category.name)


class OwnerResponse(BaseModel):
    id: UUID
    username: str


class ItemGroupResponse(BaseModel):
    id: UUID
    name: str


class ItemResponse(BaseModel):
    """Un objeto con su dueño, su categoría y su grupo (`null` si no está en ninguno)."""

    id: UUID
    name: str
    description: str | None
    category: CategoryResponse
    image_url: str | None
    requires_approval: bool
    state: ItemState
    owner: OwnerResponse
    group: ItemGroupResponse | None
    created_at: datetime

    @classmethod
    def from_view(cls, view: ItemView) -> ItemResponse:
        item = view.item
        group = (
            ItemGroupResponse(id=item.group_id, name=view.group_name)
            if item.group_id is not None and view.group_name is not None
            else None
        )
        return cls(
            id=item.id,
            name=item.name,
            description=item.description,
            category=CategoryResponse(slug=item.category, name=view.category_name),
            image_url=item.image_url,
            requires_approval=item.requires_approval,
            state=item.state,
            owner=OwnerResponse(id=item.owner_id, username=view.owner_username),
            group=group,
            created_at=item.created_at,
        )


@categories_router.get("", summary="Categorías")
async def categories(categories: Categories) -> list[CategoryResponse]:
    """El listado fijo de categorías, en su orden, con "Otra" al final."""
    return [CategoryResponse.from_category(c) for c in await list_categories(categories=categories)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Crear un objeto",
    responses=error_responses({**GROUP_NOT_FOUND, **INVALID_ITEM}),
)
async def create(body: CreateItemRequest, user: CurrentUser, ports: ItemsPorts) -> ItemResponse:
    """Nace disponible, con quien lo crea como dueño, sin grupo o en uno del que es miembro."""
    data = NewItem(
        name=body.name,
        description=body.description,
        category=body.category,
        image_url=body.image_url,
        requires_approval=body.requires_approval,
    )
    item = await create_item(data, user, body.group_id, ports=ports)
    return ItemResponse.from_view(await view_item(item, items=ports.items))


@router.get("", summary="Mis objetos")
async def list_mine(user: CurrentUser, items: Items) -> list[ItemResponse]:
    """Mis objetos, por nombre, con el grupo en el que está cada uno."""
    return [ItemResponse.from_view(view) for view in await list_my_items(user, items=items)]


@router.get("/{item_id}", summary="Ver un objeto", responses=error_responses(ITEM_NOT_FOUND))
async def detail(item: VisibleItem, items: Items) -> ItemResponse:
    """Lo ven su dueño y los miembros del grupo en el que está."""
    return ItemResponse.from_view(await view_item(item, items=items))


@group_items_router.get("", summary="Objetos del grupo", responses=error_responses(GROUP_NOT_FOUND))
async def group_items(group: MemberGroup, items: Items) -> list[ItemResponse]:
    """Los objetos del grupo, de todos sus miembros, por nombre (RN-16)."""
    return [ItemResponse.from_view(view) for view in await list_group_items(group, items=items)]
