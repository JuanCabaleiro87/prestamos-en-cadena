"""Dependencias de FastAPI: la raíz de composición de la app.

Acá, y solo acá, se eligen los adaptadores concretos de cada puerto. Los routers piden los
puertos con los alias de abajo (`Users`, `Hasher`, ...) y se los pasan a los casos de uso,
que nunca saben qué implementación recibieron. Los tests reemplazan cualquiera de estas
funciones con `app.dependency_overrides`.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from prestamos.adapters.clock import SystemClock
from prestamos.adapters.http.session_cookie import SESSION_COOKIE
from prestamos.adapters.persistence.custody import SqlAlchemyCustodyRepository
from prestamos.adapters.persistence.groups import SqlAlchemyGroupRepository
from prestamos.adapters.persistence.invitations import SqlAlchemyInvitationRepository
from prestamos.adapters.persistence.items import (
    SqlAlchemyCategoryRepository,
    SqlAlchemyItemRepository,
)
from prestamos.adapters.persistence.items_in_play import SqlAlchemyItemsInPlay
from prestamos.adapters.persistence.transfers import SqlAlchemyTransferRepository
from prestamos.adapters.persistence.users import SqlAlchemyUserRepository
from prestamos.adapters.security.tokens import JwtSessionTokens
from prestamos.application.auth import get_current_user
from prestamos.application.groups import get_admin_group, get_member_group
from prestamos.application.items import ItemPorts, get_owned_item, get_visible_item
from prestamos.application.memberships import MembershipPorts
from prestamos.application.transfers import TransferPorts, get_involved_transfer
from prestamos.config import Settings
from prestamos.domain.groups import Group
from prestamos.domain.items import Item
from prestamos.domain.transfers import Transfer
from prestamos.domain.users import User
from prestamos.ports.clock import Clock
from prestamos.ports.custody import CustodyRepository
from prestamos.ports.groups import GroupRepository, ItemsInPlay
from prestamos.ports.invitations import InvitationRepository
from prestamos.ports.items import CategoryRepository, ItemRepository
from prestamos.ports.security import PasswordHasher, SessionTokens
from prestamos.ports.transfers import TransferRepository
from prestamos.ports.users import UserRepository


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Entrega una sesión de base por request, dentro de una transacción.

    Si el endpoint termina bien, la transacción se confirma; si lanza una excepción
    (incluidas las `HTTPException` y los errores de dominio), se revierte.
    La fábrica de sesiones se crea en el arranque de la app (lifespan) y vive en `app.state`.
    """
    session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
    async with session_factory() as session, session.begin():
        yield session


# `scope="function"` cierra la dependencia (y hace el commit) antes de enviar la respuesta:
# si el commit falla, el cliente recibe un 500 y no un 201 de algo que no se guardó.
DbSession = Annotated[AsyncSession, Depends(get_session, scope="function")]


def get_settings(request: Request) -> Settings:
    """La configuración con la que se creó la app (cada app de test tiene la suya)."""
    return request.app.state.settings


AppSettings = Annotated[Settings, Depends(get_settings)]


def get_clock() -> Clock:
    return SystemClock()


def get_password_hasher(request: Request) -> PasswordHasher:
    # Uno por app y no uno por request: guarda el hash de relleno después de calcularlo.
    return request.app.state.password_hasher


def get_session_tokens(settings: AppSettings) -> SessionTokens:
    return JwtSessionTokens(settings.jwt_secret)


def get_user_repository(session: DbSession) -> UserRepository:
    return SqlAlchemyUserRepository(session)


AppClock = Annotated[Clock, Depends(get_clock)]
Hasher = Annotated[PasswordHasher, Depends(get_password_hasher)]
Tokens = Annotated[SessionTokens, Depends(get_session_tokens)]
Users = Annotated[UserRepository, Depends(get_user_repository)]


@dataclass(frozen=True)
class AuthPorts:
    """Lo que necesitan los endpoints de autenticación, en una sola dependencia.

    FastAPI arma la instancia resolviendo cada campo como una dependencia más.
    """

    users: Users
    hasher: Hasher
    tokens: Tokens
    clock: AppClock
    settings: AppSettings


Auth = Annotated[AuthPorts, Depends()]


# Declarar la cookie como esquema de seguridad hace que el OpenAPI la documente y que
# Swagger muestre un candado en las rutas protegidas. `auto_error=False`: sin cookie no
# corta acá, para responder con el mismo 401 que una cookie vencida o alterada.
session_cookie_scheme = APIKeyCookie(
    name=SESSION_COOKIE,
    auto_error=False,
    description="Token de sesión. Lo pone el registro o el inicio de sesión.",
)

LOGIN_REQUIRED_MESSAGE = "Iniciá sesión para seguir."


async def current_user(
    token: Annotated[str | None, Depends(session_cookie_scheme)],
    users: Users,
    tokens: Tokens,
    clock: AppClock,
) -> User:
    """El dueño de la sesión, leído de la base. Sin sesión válida, responde 401.

    El router protegido la pide para todas sus rutas. Si un endpoint también pide
    `CurrentUser`, FastAPI reutiliza el resultado dentro del request: no consulta dos veces.
    """
    user = (
        None
        if token is None
        else await get_current_user(token, users=users, tokens=tokens, clock=clock)
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=LOGIN_REQUIRED_MESSAGE)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def get_group_repository(session: DbSession) -> GroupRepository:
    return SqlAlchemyGroupRepository(session)


def get_invitation_repository(session: DbSession) -> InvitationRepository:
    return SqlAlchemyInvitationRepository(session)


def get_category_repository(session: DbSession) -> CategoryRepository:
    return SqlAlchemyCategoryRepository(session)


def get_item_repository(session: DbSession) -> ItemRepository:
    return SqlAlchemyItemRepository(session)


def get_items_in_play(session: DbSession) -> ItemsInPlay:
    return SqlAlchemyItemsInPlay(session)


Groups = Annotated[GroupRepository, Depends(get_group_repository)]
Invitations = Annotated[InvitationRepository, Depends(get_invitation_repository)]
AppItemsInPlay = Annotated[ItemsInPlay, Depends(get_items_in_play)]
Categories = Annotated[CategoryRepository, Depends(get_category_repository)]
Items = Annotated[ItemRepository, Depends(get_item_repository)]


def get_item_ports(
    items: Items, categories: Categories, groups: Groups, clock: AppClock
) -> ItemPorts:
    return ItemPorts(items=items, categories=categories, groups=groups, clock=clock)


ItemsPorts = Annotated[ItemPorts, Depends(get_item_ports)]


def get_transfer_repository(session: DbSession) -> TransferRepository:
    return SqlAlchemyTransferRepository(session)


def get_custody_repository(session: DbSession) -> CustodyRepository:
    return SqlAlchemyCustodyRepository(session)


Transfers = Annotated[TransferRepository, Depends(get_transfer_repository)]
Custody = Annotated[CustodyRepository, Depends(get_custody_repository)]


def get_transfer_ports(
    items: Items, transfers: Transfers, custody: Custody, groups: Groups, clock: AppClock
) -> TransferPorts:
    return TransferPorts(
        items=items, transfers=transfers, custody=custody, groups=groups, clock=clock
    )


TransfersPorts = Annotated[TransferPorts, Depends(get_transfer_ports)]


# PLR0913: cada parámetro es una dependencia que inyecta FastAPI; agruparlos escondería
# qué adaptadores se usan. Van como keyword-only, que FastAPI acepta igual.
def get_membership_ports(  # noqa: PLR0913
    *,
    users: Users,
    groups: Groups,
    invitations: Invitations,
    items_in_play: AppItemsInPlay,
    items: Items,
    clock: AppClock,
) -> MembershipPorts:
    return MembershipPorts(
        users=users,
        groups=groups,
        invitations=invitations,
        items_in_play=items_in_play,
        items=items,
        clock=clock,
    )


Memberships = Annotated[MembershipPorts, Depends(get_membership_ports)]


async def member_group(group_id: UUID, user: CurrentUser, groups: Groups) -> Group:
    """El grupo de la ruta (`/groups/{group_id}/...`), si el usuario es miembro.

    Si no lo es, responde 404, igual que para un grupo inexistente (ver ADR 0005).
    """
    return await get_member_group(group_id, user, groups=groups)


async def admin_group(group_id: UUID, user: CurrentUser, groups: Groups) -> Group:
    """El grupo de la ruta, si el usuario lo administra: 403 para el miembro común."""
    return await get_admin_group(group_id, user, groups=groups)


# Un endpoint que pide `group: AdminGroup` no puede olvidarse de verificar el permiso:
# sin la verificación, no tiene el grupo.
MemberGroup = Annotated[Group, Depends(member_group)]
AdminGroup = Annotated[Group, Depends(admin_group)]


async def visible_item(item_id: UUID, user: CurrentUser, items: Items, groups: Groups) -> Item:
    """El objeto de la ruta (`/items/{item_id}`), si el usuario lo puede ver.

    Lo ven su dueño y los miembros del grupo en el que está. Para los demás responde 404,
    igual que para un objeto inexistente (ver ADR 0005).
    """
    return await get_visible_item(item_id, user, items=items, groups=groups)


async def owned_item(item_id: UUID, user: CurrentUser, items: Items, groups: Groups) -> Item:
    """El objeto de la ruta, si el usuario es su dueño: 403 para quien solo lo ve (RN-05)."""
    return await get_owned_item(item_id, user, items=items, groups=groups)


VisibleItem = Annotated[Item, Depends(visible_item)]
OwnedItem = Annotated[Item, Depends(owned_item)]


async def involved_transfer(transfer_id: UUID, user: CurrentUser, transfers: Transfers) -> Transfer:
    """El pedido de la ruta (`/transfers/{transfer_id}`), si el usuario participa de él.

    Participan quien lo pidió, quien tiene el objeto y su dueño. Para los demás, incluido
    el administrador del grupo, responde 404 (ver ADR 0005). Qué acción puede hacer cada
    participante lo decide el dominio (403).
    """
    return await get_involved_transfer(transfer_id, user, transfers=transfers)


InvolvedTransfer = Annotated[Transfer, Depends(involved_transfer)]
