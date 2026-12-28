"""Router de grupos: crearlos, listarlos, verlos y editarlos.

Como en el resto de la API, los endpoints solo traducen HTTP. La autorización llega con
las dependencias `MemberGroup` y `AdminGroup`: el endpoint recibe el grupo ya autorizado.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict, Field

from prestamos.adapters.http.dependencies import (
    AdminGroup,
    AppClock,
    CurrentUser,
    Groups,
    MemberGroup,
)
from prestamos.adapters.http.errors import error_responses
from prestamos.application.groups import (
    GroupDetail,
    create_group,
    edit_group,
    get_group_detail,
    list_my_groups,
)
from prestamos.domain.groups import (
    GROUP_DESCRIPTION_MAX_LENGTH,
    GROUP_NAME_MAX_LENGTH,
    GROUP_NAME_MIN_LENGTH,
    Group,
)
from prestamos.ports.groups import GroupSummary

router = APIRouter(prefix="/groups", tags=["grupos"])

NOT_A_MEMBER = {status.HTTP_404_NOT_FOUND: "El grupo no existe, o no sos miembro."}
NOT_THE_ADMIN = {
    **NOT_A_MEMBER,
    status.HTTP_403_FORBIDDEN: "Sos miembro, pero no el administrador.",
}
INVALID_GROUP = {status.HTTP_422_UNPROCESSABLE_CONTENT: "Nombre o descripción inválidos."}


class CreateGroupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=GROUP_NAME_MIN_LENGTH, max_length=GROUP_NAME_MAX_LENGTH, examples=["Taller"]
    )
    description: str | None = Field(
        default=None, max_length=GROUP_DESCRIPTION_MAX_LENGTH, examples=["Herramientas del barrio"]
    )


class EditGroupRequest(BaseModel):
    """Los campos ausentes no cambian. Una descripción vacía la borra."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        default=None, min_length=GROUP_NAME_MIN_LENGTH, max_length=GROUP_NAME_MAX_LENGTH
    )
    description: str | None = Field(default=None, max_length=GROUP_DESCRIPTION_MAX_LENGTH)


class GroupResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    admin_id: UUID
    created_at: datetime

    @classmethod
    def from_group(cls, group: Group) -> GroupResponse:
        return cls(
            id=group.id,
            name=group.name,
            description=group.description,
            admin_id=group.admin_id,
            created_at=group.created_at,
        )


class GroupSummaryResponse(BaseModel):
    """Un grupo en el listado: si lo administro y cuántos miembros tiene."""

    id: UUID
    name: str
    description: str | None
    is_admin: bool
    member_count: int

    @classmethod
    def from_summary(cls, summary: GroupSummary) -> GroupSummaryResponse:
        return cls(
            id=summary.group.id,
            name=summary.group.name,
            description=summary.group.description,
            is_admin=summary.is_admin,
            member_count=summary.member_count,
        )


class MemberResponse(BaseModel):
    id: UUID
    username: str
    joined_at: datetime


class GroupDetailResponse(GroupResponse):
    """El grupo con sus miembros: el administrador primero y los demás por llegada."""

    members: list[MemberResponse]

    @classmethod
    def from_detail(cls, detail: GroupDetail) -> GroupDetailResponse:
        return cls(
            **GroupResponse.from_group(detail.group).model_dump(),
            members=[
                MemberResponse(id=m.user_id, username=m.username, joined_at=m.joined_at)
                for m in detail.members
            ],
        )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Crear un grupo",
    responses=error_responses(INVALID_GROUP),
)
async def create(
    body: CreateGroupRequest, user: CurrentUser, groups: Groups, clock: AppClock
) -> GroupResponse:
    """Quien lo crea queda como administrador y como su primer miembro."""
    group = await create_group(body.name, body.description, user, groups=groups, clock=clock)
    return GroupResponse.from_group(group)


@router.get("", summary="Mis grupos")
async def list_mine(user: CurrentUser, groups: Groups) -> list[GroupSummaryResponse]:
    """Los grupos de los que soy miembro, por nombre."""
    return [GroupSummaryResponse.from_summary(s) for s in await list_my_groups(user, groups=groups)]


@router.get("/{group_id}", summary="Ver un grupo", responses=error_responses(NOT_A_MEMBER))
async def detail(group: MemberGroup, groups: Groups) -> GroupDetailResponse:
    return GroupDetailResponse.from_detail(await get_group_detail(group, groups=groups))


@router.patch(
    "/{group_id}",
    summary="Editar un grupo",
    responses=error_responses({**NOT_THE_ADMIN, **INVALID_GROUP}),
)
async def edit(body: EditGroupRequest, group: AdminGroup, groups: Groups) -> GroupResponse:
    edited = await edit_group(group, name=body.name, description=body.description, groups=groups)
    return GroupResponse.from_group(edited)
