"""Implementaciones en memoria de los puertos, para probar los casos de uso sin base.

Cada fake cumple su puerto por estructura (tienen los mismos métodos), sin heredar de él.
Al final del archivo, pyright verifica que de verdad lo cumplen.
"""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

from prestamos.domain.custody import CustodyEvent
from prestamos.domain.groups import Group, Membership
from prestamos.domain.invitations import AlreadyInvitedError, Invitation, InvitationStatus
from prestamos.domain.items import Category, Item, ItemState
from prestamos.domain.sessions import SESSION_DURATION
from prestamos.domain.transfers import Transfer
from prestamos.domain.users import User, UsernameTakenError
from prestamos.ports.clock import Clock
from prestamos.ports.custody import CustodyEntry, CustodyRepository
from prestamos.ports.groups import GroupRepository, GroupSummary, ItemsInPlay, MemberView
from prestamos.ports.invitations import InvitationRepository, PendingInvitation
from prestamos.ports.items import CategoryRepository, ItemRepository, ItemView
from prestamos.ports.security import PasswordHasher, SessionTokens
from prestamos.ports.transfers import TransferRepository, TransferView
from prestamos.ports.users import UserRepository

# Hora fija de los tests que no la avanzan.
NOW = datetime(2026, 12, 23, 18, 30, tzinfo=UTC)

# Algunas categorías del seed, en su orden. El listado completo lo carga la migración.
FAKE_CATEGORIES = (
    Category(slug="libros", name="Libros"),
    Category(slug="herramientas", name="Herramientas"),
    Category(slug="otra", name="Otra"),
)


@dataclass
class InMemoryDatabase:
    """Las "tablas" que comparten los repositorios en memoria.

    Como en la base real, un repositorio puede consultar datos de otro: la búsqueda de
    candidatos, por ejemplo, mira las membresías y las invitaciones.
    """

    users: dict[UUID, User] = field(default_factory=dict[UUID, User])
    groups: dict[UUID, Group] = field(default_factory=dict[UUID, Group])
    memberships: dict[tuple[UUID, UUID], Membership] = field(
        default_factory=dict[tuple[UUID, UUID], Membership]
    )
    invitations: dict[UUID, Invitation] = field(default_factory=dict[UUID, Invitation])
    items: dict[UUID, Item] = field(default_factory=dict[UUID, Item])
    # Los objetos eliminados siguen en `items` (borrado lógico), pero ningún método los ve.
    deleted_items: set[UUID] = field(default_factory=set[UUID])
    transfers: dict[UUID, Transfer] = field(default_factory=dict[UUID, Transfer])
    custody: list[CustodyEvent] = field(default_factory=list[CustodyEvent])
    # Qué se bloqueó, en orden, para verificar que los casos de uso piden los locks.
    locks: list[tuple[str, UUID]] = field(default_factory=list[tuple[str, UUID]])

    def holder_of(self, item: Item) -> UUID:
        """Como en la base: quien recibió el objeto en el último evento, o su dueño."""
        events = [event for event in self.custody if event.item_id == item.id]
        return events[-1].to_user_id if events else item.owner_id

    def is_returning(self, item: Item) -> bool:
        """Como en la base: si el traspaso en curso del objeto es una devolución."""
        return any(
            transfer.item_id == item.id and transfer.status.is_active and transfer.is_return
            for transfer in self.transfers.values()
        )

    def is_member(self, group_id: UUID, user_id: UUID) -> bool:
        return (group_id, user_id) in self.memberships

    def pending_invitation(self, group_id: UUID, user_id: UUID) -> Invitation | None:
        return next(
            (
                invitation
                for invitation in self.invitations.values()
                if invitation.group_id == group_id
                and invitation.invitee_id == user_id
                and invitation.status is InvitationStatus.PENDING
            ),
            None,
        )


class InMemoryUserRepository:
    def __init__(self, db: InMemoryDatabase | None = None) -> None:
        self.db = db or InMemoryDatabase()
        self.users = self.db.users

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    async def get_by_username(self, username: str) -> User | None:
        return next((user for user in self.users.values() if user.username == username), None)

    async def search_candidates(self, group_id: UUID, text: str, limit: int) -> list[User]:
        matches = sorted(
            (
                user
                for user in self.users.values()
                if text in user.username
                and not self.db.is_member(group_id, user.id)
                and self.db.pending_invitation(group_id, user.id) is None
            ),
            key=lambda user: user.username,
        )
        return matches[:limit]

    async def add(self, user: User) -> None:
        if await self.get_by_username(user.username):
            raise UsernameTakenError
        self.users[user.id] = replace(user)


class InMemoryGroupRepository:
    def __init__(self, db: InMemoryDatabase) -> None:
        self.db = db

    async def add(self, group: Group) -> None:
        self.db.groups[group.id] = group

    async def update(self, group: Group) -> None:
        self.db.groups[group.id] = group

    async def get(self, group_id: UUID) -> Group | None:
        return self.db.groups.get(group_id)

    async def list_for_member(self, user_id: UUID) -> list[GroupSummary]:
        summaries = [
            GroupSummary(
                group=group,
                is_admin=group.admin_id == user_id,
                member_count=sum(1 for gid, _ in self.db.memberships if gid == group.id),
            )
            for group in self.db.groups.values()
            if self.db.is_member(group.id, user_id)
        ]
        return sorted(summaries, key=lambda summary: summary.group.name)

    async def get_membership(self, group_id: UUID, user_id: UUID) -> Membership | None:
        return self.db.memberships.get((group_id, user_id))

    async def get_membership_for_update(self, group_id: UUID, user_id: UUID) -> Membership | None:
        self.db.locks.append(("membership_for_update", user_id))
        return self.db.memberships.get((group_id, user_id))

    async def get_membership_for_share(self, group_id: UUID, user_id: UUID) -> Membership | None:
        self.db.locks.append(("membership_for_share", user_id))
        return self.db.memberships.get((group_id, user_id))

    async def list_members(self, group_id: UUID) -> list[MemberView]:
        members = [
            MemberView(
                user_id=membership.user_id,
                username=self.db.users[membership.user_id].username,
                joined_at=membership.joined_at,
            )
            for membership in self.db.memberships.values()
            if membership.group_id == group_id
        ]
        return sorted(members, key=lambda member: member.joined_at)

    async def add_member(self, membership: Membership) -> None:
        self.db.memberships[(membership.group_id, membership.user_id)] = membership

    async def remove_member(self, group_id: UUID, user_id: UUID) -> None:
        self.db.memberships.pop((group_id, user_id), None)


class InMemoryInvitationRepository:
    def __init__(self, db: InMemoryDatabase) -> None:
        self.db = db

    async def add(self, invitation: Invitation) -> None:
        if self.db.pending_invitation(invitation.group_id, invitation.invitee_id):
            raise AlreadyInvitedError
        self.db.invitations[invitation.id] = invitation

    async def get_for_update(self, invitation_id: UUID) -> Invitation | None:
        return self.db.invitations.get(invitation_id)

    async def save(self, invitation: Invitation) -> None:
        self.db.invitations[invitation.id] = invitation

    async def list_pending_for_group(self, group_id: UUID) -> list[PendingInvitation]:
        return self._pending(lambda invitation: invitation.group_id == group_id)

    async def list_pending_for_invitee(self, user_id: UUID) -> list[PendingInvitation]:
        return self._pending(lambda invitation: invitation.invitee_id == user_id)

    def _pending(self, matches: Callable[[Invitation], bool]) -> list[PendingInvitation]:
        pending = [
            PendingInvitation(
                id=invitation.id,
                group_id=invitation.group_id,
                group_name=self.db.groups[invitation.group_id].name,
                invitee_id=invitation.invitee_id,
                invitee_username=self.db.users[invitation.invitee_id].username,
                invited_by_username=self.db.users[invitation.invited_by].username,
                created_at=invitation.created_at,
            )
            for invitation in self.db.invitations.values()
            if invitation.status is InvitationStatus.PENDING and matches(invitation)
        ]
        return sorted(pending, key=lambda invitation: invitation.created_at)


class InMemoryCategoryRepository:
    def __init__(self, categories: tuple[Category, ...] = FAKE_CATEGORIES) -> None:
        self.categories = categories

    async def list_all(self) -> list[Category]:
        return list(self.categories)

    async def get(self, slug: str) -> Category | None:
        return next((category for category in self.categories if category.slug == slug), None)


class InMemoryItemRepository:
    def __init__(self, db: InMemoryDatabase, categories: InMemoryCategoryRepository) -> None:
        self.db = db
        self.categories = categories

    async def add(self, item: Item) -> None:
        self.db.items[item.id] = item

    async def update(self, item: Item) -> None:
        self.db.items[item.id] = item

    async def delete(self, item_id: UUID, now: datetime) -> None:
        self.db.deleted_items.add(item_id)

    async def get(self, item_id: UUID) -> Item | None:
        return self._live(item_id)

    async def get_for_update(self, item_id: UUID) -> Item | None:
        self.db.locks.append(("item", item_id))
        return self._live(item_id)

    async def lock_owned_in_group(self, group_id: UUID, owner_id: UUID) -> None:
        self.db.locks.append(("owned_items", owner_id))

    async def get_view(self, item_id: UUID) -> ItemView | None:
        item = self._live(item_id)
        return self._view(item) if item else None

    async def list_for_owner(self, owner_id: UUID) -> list[ItemView]:
        return self._sorted_views(lambda item: item.owner_id == owner_id)

    async def list_for_group(self, group_id: UUID) -> list[ItemView]:
        return self._sorted_views(lambda item: item.group_id == group_id)

    async def remove_from_group(self, group_id: UUID, owner_id: UUID) -> None:
        for item in list(self.db.items.values()):
            if item.group_id == group_id and item.owner_id == owner_id:
                self.db.items[item.id] = replace(item, group_id=None)

    def _live(self, item_id: UUID) -> Item | None:
        """El objeto si no está eliminado, con quién lo tiene según la cadena y si está
        volviendo a su dueño, según sus traspasos."""
        item = self.db.items.get(item_id)
        if item is None or item_id in self.db.deleted_items:
            return None
        events = [event for event in self.db.custody if event.item_id == item.id]
        return replace(
            item,
            holder_id=self.db.holder_of(item),
            returning=self.db.is_returning(item),
            last_handover_at=events[-1].occurred_at if events else None,
        )

    def _sorted_views(self, matches: Callable[[Item], bool]) -> list[ItemView]:
        live = (self._live(item_id) for item_id in self.db.items)
        items = sorted((item for item in live if item and matches(item)), key=lambda i: i.name)
        return [self._view(item) for item in items]

    def _view(self, item: Item) -> ItemView:
        category = next(c for c in self.categories.categories if c.slug == item.category)
        group = self.db.groups.get(item.group_id) if item.group_id else None
        return ItemView(
            item=item,
            owner_username=self.db.users[item.owner_id].username,
            holder_username=self.db.users[item.holder_id].username,
            category_name=category.name,
            group_name=group.name if group else None,
        )


class InMemoryTransferRepository:
    def __init__(self, db: InMemoryDatabase) -> None:
        self.db = db

    async def add(self, transfer: Transfer) -> None:
        self.db.transfers[transfer.id] = transfer

    async def update(self, transfer: Transfer) -> None:
        self.db.transfers[transfer.id] = transfer

    async def get(self, transfer_id: UUID) -> Transfer | None:
        return self.db.transfers.get(transfer_id)

    async def get_for_update(self, transfer_id: UUID) -> Transfer | None:
        self.db.locks.append(("transfer", transfer_id))
        return self.db.transfers.get(transfer_id)

    async def get_active_for_item_for_update(self, item_id: UUID) -> Transfer | None:
        self.db.locks.append(("active_transfer", item_id))
        return next(
            (t for t in self.db.transfers.values() if t.item_id == item_id and t.status.is_active),
            None,
        )

    async def get_view(self, transfer_id: UUID) -> TransferView | None:
        transfer = self.db.transfers.get(transfer_id)
        return self._view(transfer) if transfer else None

    async def list_active_for(self, user_id: UUID) -> list[TransferView]:
        active = [
            transfer
            for transfer in self.db.transfers.values()
            if transfer.status.is_active and user_id in transfer.participants
        ]
        # Del más nuevo al más viejo: los ids son UUID v7, ordenados por creación.
        active.sort(key=lambda transfer: (transfer.created_at, transfer.id), reverse=True)
        return [self._view(transfer) for transfer in active]

    def _view(self, transfer: Transfer) -> TransferView:
        users = self.db.users
        return TransferView(
            transfer=transfer,
            item_name=self.db.items[transfer.item_id].name,
            requester_username=users[transfer.requester_id].username,
            holder_username=users[transfer.holder_id].username,
            owner_username=users[transfer.owner_id].username,
        )


class InMemoryCustodyRepository:
    def __init__(self, db: InMemoryDatabase) -> None:
        self.db = db

    async def add(self, event: CustodyEvent) -> None:
        self.db.custody.append(event)

    async def list_for_item(self, item_id: UUID) -> list[CustodyEntry]:
        users = self.db.users
        return [
            CustodyEntry(event=event, to_username=users[event.to_user_id].username)
            # El mismo orden que la base, aunque los eventos se hayan cargado desordenados.
            for event in sorted(self.db.custody, key=lambda e: (e.occurred_at, e.id))
            if event.item_id == item_id
        ]


class FakeItemsInPlay:
    """Responde que hay objetos en juego para los pares (grupo, usuario) que se marcan."""

    def __init__(self) -> None:
        self.in_play: set[tuple[UUID, UUID]] = set()

    async def has_items_in_play(self, group_id: UUID, user_id: UUID) -> bool:
        return (group_id, user_id) in self.in_play


class FakePasswordHasher:
    """Hash instantáneo y reversible a simple vista: solo sirve para los tests."""

    PREFIX = "hash-falso:"

    def __init__(self) -> None:
        self.dummy_verifications: list[str] = []

    async def hash(self, password: str) -> str:
        return f"{self.PREFIX}{password}"

    async def verify(self, password_hash: str, password: str) -> bool:
        return password_hash == f"{self.PREFIX}{password}"

    async def dummy_verify(self, password: str) -> None:
        self.dummy_verifications.append(password)


class FakeSessionTokens:
    """Tokens opacos guardados en memoria, con el mismo vencimiento que los reales."""

    def __init__(self) -> None:
        self._issued: dict[str, tuple[UUID, datetime]] = {}

    def issue(self, user_id: UUID, now: datetime) -> str:
        token = f"token-{len(self._issued)}"
        self._issued[token] = (user_id, now + SESSION_DURATION)
        return token

    def read(self, token: str, now: datetime) -> UUID | None:
        user_id, expires_at = self._issued.get(token, (None, now))
        return user_id if now < expires_at else None


class FixedClock:
    """Reloj que no avanza solo: el test lo mueve con `advance`."""

    def __init__(self, now: datetime) -> None:
        self.current = now

    def now(self) -> datetime:
        return self.current

    def advance(self, delta: timedelta) -> None:
        self.current += delta


def fakes_match_their_ports(
    now: datetime,
) -> tuple[
    UserRepository,
    PasswordHasher,
    SessionTokens,
    Clock,
    GroupRepository,
    InvitationRepository,
    ItemsInPlay,
    CategoryRepository,
    ItemRepository,
    TransferRepository,
    CustodyRepository,
]:
    """No se llama nunca: pyright falla acá si un fake deja de cumplir su puerto."""
    db = InMemoryDatabase()
    return (
        InMemoryUserRepository(db),
        FakePasswordHasher(),
        FakeSessionTokens(),
        FixedClock(now),
        InMemoryGroupRepository(db),
        InMemoryInvitationRepository(db),
        FakeItemsInPlay(),
        InMemoryCategoryRepository(),
        InMemoryItemRepository(db, InMemoryCategoryRepository()),
        InMemoryTransferRepository(db),
        InMemoryCustodyRepository(db),
    )


async def add_user(users: InMemoryUserRepository, username: str) -> User:
    """Crea una cuenta directamente en el repositorio, sin pasar por el registro."""
    user = User(id=uuid7(), username=username, password_hash=f"hash-de-{username}", created_at=NOW)
    await users.add(user)
    return user


async def add_item(  # noqa: PLR0913 -- helper de tests: cada dato tiene su valor por defecto
    items: InMemoryItemRepository,
    owner: User,
    *,
    name: str = "Taladro",
    group: Group | None = None,
    state: ItemState = ItemState.AVAILABLE,
    category: str = "herramientas",
) -> Item:
    """Guarda un objeto directamente en el repositorio, sin pasar por `create_item`."""
    item = Item(
        id=uuid7(),
        owner_id=owner.id,
        holder_id=owner.id,
        group_id=group.id if group else None,
        name=name,
        description=None,
        category=category,
        image_url=None,
        requires_approval=True,
        state=state,
        created_at=NOW,
    )
    await items.add(item)
    return item


def lend_item(db: InMemoryDatabase, item: Item, holder: User, at: datetime = NOW) -> Item:
    """Deja el objeto prestado a `holder`, con su evento en la cadena de custodia en `at`."""
    db.custody.append(
        CustodyEvent(
            id=uuid7(),
            item_id=item.id,
            transfer_id=uuid7(),
            from_user_id=db.holder_of(item),
            to_user_id=holder.id,
            occurred_at=at,
        )
    )
    lent = replace(item, holder_id=holder.id, state=ItemState.LENT)
    db.items[item.id] = lent
    return lent


@dataclass
class Fakes:
    """Todos los fakes de un test de casos de uso, sobre la misma base en memoria."""

    users: InMemoryUserRepository
    groups: InMemoryGroupRepository
    invitations: InMemoryInvitationRepository
    items_in_play: FakeItemsInPlay
    clock: FixedClock
    categories: InMemoryCategoryRepository
    items: InMemoryItemRepository
    transfers: InMemoryTransferRepository
    custody: InMemoryCustodyRepository
