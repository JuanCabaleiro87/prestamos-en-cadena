"""Repositorio de grupos y membresías con SQLAlchemy."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from prestamos.adapters.persistence.models import GroupRecord, MembershipRecord, UserRecord
from prestamos.domain.groups import Group, Membership
from prestamos.ports.groups import GroupSummary, MemberView


class SqlAlchemyGroupRepository:
    """Implementa el puerto `GroupRepository` sobre la sesión del request."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, group: Group) -> None:
        self._session.add(_to_record(group))
        await self._session.flush()

    async def update(self, group: Group) -> None:
        record = await self._session.get_one(GroupRecord, group.id)
        record.name = group.name
        record.description = group.description
        await self._session.flush()

    async def get(self, group_id: UUID) -> Group | None:
        record = await self._session.get(GroupRecord, group_id)
        return _to_domain(record) if record else None

    async def list_for_member(self, user_id: UUID) -> list[GroupSummary]:
        mine = aliased(MembershipRecord)
        everyone = aliased(MembershipRecord)
        rows = await self._session.execute(
            select(GroupRecord, func.count(everyone.user_id))
            # El join con `mine` deja solo los grupos del usuario; el de `everyone` cuenta
            # a todos sus miembros.
            .join(mine, (mine.group_id == GroupRecord.id) & (mine.user_id == user_id))
            .join(everyone, everyone.group_id == GroupRecord.id)
            .group_by(GroupRecord.id)
            .order_by(GroupRecord.name, GroupRecord.id)
        )
        return [
            GroupSummary(
                group=_to_domain(record),
                is_admin=record.admin_id == user_id,
                member_count=member_count,
            )
            for record, member_count in rows
        ]

    async def get_membership(self, group_id: UUID, user_id: UUID) -> Membership | None:
        record = await self._session.get(MembershipRecord, (group_id, user_id))
        if record is None:
            return None
        return Membership(
            group_id=record.group_id, user_id=record.user_id, joined_at=record.joined_at
        )

    async def get_membership_for_update(self, group_id: UUID, user_id: UUID) -> Membership | None:
        return await self._locked_membership(group_id, user_id, read=False)

    async def get_membership_for_share(self, group_id: UUID, user_id: UUID) -> Membership | None:
        return await self._locked_membership(group_id, user_id, read=True)

    async def _locked_membership(
        self, group_id: UUID, user_id: UUID, *, read: bool
    ) -> Membership | None:
        # `read=True` es FOR SHARE: varios pedidos pueden tenerla a la vez, pero nadie la
        # borra hasta que terminen. `read=False` es FOR UPDATE, exclusivo.
        record = await self._session.scalar(
            select(MembershipRecord)
            .where(MembershipRecord.group_id == group_id, MembershipRecord.user_id == user_id)
            .with_for_update(read=read)
            .execution_options(populate_existing=True)
        )
        if record is None:
            return None
        return Membership(
            group_id=record.group_id, user_id=record.user_id, joined_at=record.joined_at
        )

    async def list_members(self, group_id: UUID) -> list[MemberView]:
        rows = await self._session.execute(
            select(MembershipRecord.user_id, UserRecord.username, MembershipRecord.joined_at)
            .join(UserRecord, UserRecord.id == MembershipRecord.user_id)
            .where(MembershipRecord.group_id == group_id)
            .order_by(MembershipRecord.joined_at, UserRecord.username)
        )
        return [
            MemberView(user_id=user_id, username=username, joined_at=joined_at)
            for user_id, username, joined_at in rows
        ]

    async def add_member(self, membership: Membership) -> None:
        # Savepoint y flush, como en el alta de usuarios: si la membresía ya existe, falla
        # acá (por la clave primaria) y la transacción del request sigue usable.
        async with self._session.begin_nested():
            self._session.add(
                MembershipRecord(
                    group_id=membership.group_id,
                    user_id=membership.user_id,
                    joined_at=membership.joined_at,
                )
            )
            await self._session.flush()

    async def remove_member(self, group_id: UUID, user_id: UUID) -> None:
        await self._session.execute(
            delete(MembershipRecord).where(
                MembershipRecord.group_id == group_id, MembershipRecord.user_id == user_id
            )
        )


def _to_domain(record: GroupRecord) -> Group:
    return Group(
        id=record.id,
        name=record.name,
        description=record.description,
        admin_id=record.admin_id,
        created_at=record.created_at,
    )


def _to_record(group: Group) -> GroupRecord:
    return GroupRecord(
        id=group.id,
        name=group.name,
        description=group.description,
        admin_id=group.admin_id,
        created_at=group.created_at,
    )
