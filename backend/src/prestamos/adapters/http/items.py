"""Routers de categorías y objetos.

Como en el resto de la API, los endpoints solo traducen HTTP: las reglas viven en los
casos de uso y en el dominio.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from prestamos.adapters.http.dependencies import (
    AppClock,
    Categories,
    CurrentUser,
    Custody,
    Items,
    ItemsPorts,
    MemberGroup,
    OwnedItem,
    TransfersPorts,
    VisibleItem,
)
from prestamos.adapters.http.errors import error_responses
from prestamos.adapters.persistence.models import CATEGORY_SLUG_MAX_LENGTH
from prestamos.application.custody import StretchView, view_custody_chain
from prestamos.application.items import (
    ItemChanges,
    NewItem,
    create_item,
    delete_item,
    edit_item,
    list_categories,
    list_group_items,
    list_my_items,
    set_item_group,
    view_item,
)
from prestamos.application.transfers import reclaim_item
from prestamos.domain.items import (
    IMAGE_URL_MAX_LENGTH,
    ITEM_DESCRIPTION_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ITEM_NAME_MIN_LENGTH,
    Category,
    ItemAction,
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
NOT_THE_OWNER = {
    **ITEM_NOT_FOUND,
    status.HTTP_403_FORBIDDEN: "Lo ves, pero no sos su dueño.",
}
NOT_WITH_OWNER = {status.HTTP_409_CONFLICT: "El objeto no está en poder de su dueño (RN-11)."}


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


class EditItemRequest(BaseModel):
    """Los campos ausentes no cambian. Una descripción o una imagen vacía la borra."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        default=None, min_length=ITEM_NAME_MIN_LENGTH, max_length=ITEM_NAME_MAX_LENGTH
    )
    description: str | None = Field(default=None, max_length=ITEM_DESCRIPTION_MAX_LENGTH)
    category: str | None = Field(default=None, max_length=CATEGORY_SLUG_MAX_LENGTH)
    image_url: str | None = Field(default=None, max_length=IMAGE_URL_MAX_LENGTH)
    requires_approval: bool | None = None


class SetItemGroupRequest(BaseModel):
    """`group_id` es obligatorio: un grupo del que el dueño es miembro, o `null` para
    quitar el objeto de su grupo."""

    model_config = ConfigDict(extra="forbid")

    group_id: UUID | None


class CategoryResponse(BaseModel):
    slug: str
    name: str

    @classmethod
    def from_category(cls, category: Category) -> CategoryResponse:
        return cls(slug=category.slug, name=category.name)


class OwnerResponse(BaseModel):
    """Una persona del objeto: su dueño o quien lo tiene ahora."""

    id: UUID
    username: str


class ItemGroupResponse(BaseModel):
    id: UUID
    name: str


class ItemResponse(BaseModel):
    """Un objeto con su dueño, quien lo tiene ahora (RN-16), su categoría y su grupo
    (`null` si no está en ninguno).

    `reclaimed` es la marca de RN-15. `actions` sale del dominio: lo que puede hacer
    quien pregunta (pedirlo, devolverlo o reclamarlo), para que la interfaz no repita
    las reglas. `held_days` es el contador de RN-29: cuántos días lleva con el objeto
    quien lo tiene, solo para su dueño y solo si no lo tiene él (RN-29a).
    """

    id: UUID
    name: str
    description: str | None
    category: CategoryResponse
    image_url: str | None
    requires_approval: bool
    state: ItemState
    owner: OwnerResponse
    holder: OwnerResponse
    group: ItemGroupResponse | None
    created_at: datetime
    reclaimed: bool
    actions: list[ItemAction]
    held_days: int | None

    @classmethod
    def from_view(cls, view: ItemView, user_id: UUID, now: datetime) -> ItemResponse:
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
            holder=OwnerResponse(id=item.holder_id, username=view.holder_username),
            group=group,
            created_at=item.created_at,
            reclaimed=item.reclaimed,
            actions=list(item.actions_for(user_id)),
            held_days=item.held_days_for(user_id, now),
        )


class StretchResponse(BaseModel):
    """Un tramo de la cadena: quién tuvo el objeto, desde cuándo, hasta cuándo (`null` en
    el actual) y cuántos días completos."""

    holder: OwnerResponse
    since: datetime
    until: datetime | None
    days: int

    @classmethod
    def from_view(cls, view: StretchView) -> StretchResponse:
        return cls(
            holder=OwnerResponse(id=view.holder_id, username=view.holder_username),
            since=view.since,
            until=view.until,
            days=view.days,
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
async def create(
    body: CreateItemRequest, user: CurrentUser, ports: ItemsPorts, clock: AppClock
) -> ItemResponse:
    """Nace disponible, con quien lo crea como dueño, sin grupo o en uno del que es miembro."""
    data = NewItem(
        name=body.name,
        description=body.description,
        category=body.category,
        image_url=body.image_url,
        requires_approval=body.requires_approval,
    )
    item = await create_item(data, user, body.group_id, ports=ports)
    return ItemResponse.from_view(await view_item(item, items=ports.items), user.id, clock.now())


@router.get("", summary="Mis objetos")
async def list_mine(user: CurrentUser, items: Items, clock: AppClock) -> list[ItemResponse]:
    """Mis objetos, por nombre, con el grupo en el que está cada uno."""
    return [
        ItemResponse.from_view(view, user.id, clock.now())
        for view in await list_my_items(user, items=items)
    ]


@router.get("/{item_id}", summary="Ver un objeto", responses=error_responses(ITEM_NOT_FOUND))
async def detail(
    item: VisibleItem, user: CurrentUser, items: Items, clock: AppClock
) -> ItemResponse:
    """Lo ven su dueño y los miembros del grupo en el que está."""
    return ItemResponse.from_view(await view_item(item, items=items), user.id, clock.now())


@group_items_router.get("", summary="Objetos del grupo", responses=error_responses(GROUP_NOT_FOUND))
async def group_items(
    group: MemberGroup, user: CurrentUser, items: Items, clock: AppClock
) -> list[ItemResponse]:
    """Los objetos del grupo, de todos sus miembros, por nombre (RN-16)."""
    views = await list_group_items(group, items=items)
    return [ItemResponse.from_view(view, user.id, clock.now()) for view in views]


@router.patch(
    "/{item_id}",
    summary="Editar un objeto",
    responses=error_responses({**NOT_THE_OWNER, **INVALID_ITEM}),
)
async def edit(
    body: EditItemRequest, item: OwnedItem, ports: ItemsPorts, clock: AppClock
) -> ItemResponse:
    """Se puede editar en cualquier estado: RN-11 solo restringe dónde está el objeto."""
    changes = ItemChanges(
        name=body.name,
        description=body.description,
        category=body.category,
        image_url=body.image_url,
        requires_approval=body.requires_approval,
    )
    edited = await edit_item(item, changes, ports=ports)
    return ItemResponse.from_view(
        await view_item(edited, items=ports.items), item.owner_id, clock.now()
    )


@router.put(
    "/{item_id}/group",
    summary="Cambiar el grupo de un objeto",
    responses=error_responses(
        {
            **NOT_THE_OWNER,
            **NOT_WITH_OWNER,
            status.HTTP_404_NOT_FOUND: "El objeto o el grupo no existen, o no los podés ver.",
        }
    ),
)
async def set_group(
    body: SetItemGroupRequest, item: OwnedItem, ports: ItemsPorts, clock: AppClock
) -> ItemResponse:
    """Lo pone en un grupo, lo cambia o lo quita (RN-10), solo si lo tiene su dueño (RN-11).

    Un grupo del que el dueño no es miembro responde 404, como en las rutas de grupo.
    """
    moved = await set_item_group(item, body.group_id, ports=ports)
    return ItemResponse.from_view(
        await view_item(moved, items=ports.items), item.owner_id, clock.now()
    )


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un objeto",
    responses=error_responses({**NOT_THE_OWNER, **NOT_WITH_OWNER}),
)
async def delete(item: OwnedItem, ports: ItemsPorts) -> None:
    """Solo si lo tiene su dueño (RN-11)."""
    await delete_item(item, ports=ports)


@router.post(
    "/{item_id}/reclaim",
    summary="Reclamar un objeto",
    responses=error_responses(
        {
            **NOT_THE_OWNER,
            status.HTTP_409_CONFLICT: "Lo tiene su dueño, ya está reclamado o está volviendo.",
        }
    ),
)
async def reclaim(
    item: OwnedItem, user: CurrentUser, ports: TransfersPorts, clock: AppClock
) -> ItemResponse:
    """El dueño lo reclama, lo tenga quien lo tenga (RN-24): queda marcado y se cancela el
    pedido en curso (RN-24a). Después, solo se puede devolver."""
    reclaimed = await reclaim_item(item, user, ports=ports)
    return ItemResponse.from_view(
        await view_item(reclaimed, items=ports.items), item.owner_id, clock.now()
    )


@router.get(
    "/{item_id}/custody",
    summary="Cadena de custodia de un objeto",
    responses=error_responses(NOT_THE_OWNER),
)
async def custody(
    item: OwnedItem, custody: Custody, items: Items, clock: AppClock
) -> list[StretchResponse]:
    """Quién lo tuvo, desde cuándo y hasta cuándo, del tramo más reciente al más viejo
    (RN-27). Solo la ve su dueño (RN-29a)."""
    stretches = await view_custody_chain(item, custody=custody, items=items, clock=clock)
    return [StretchResponse.from_view(stretch) for stretch in stretches]
