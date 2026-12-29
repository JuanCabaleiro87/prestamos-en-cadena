"""Modelos de SQLAlchemy: cómo se guardan las entidades en PostgreSQL.

Son distintos de las entidades del dominio a propósito: el dominio no conoce SQLAlchemy,
y cada repositorio traduce entre los dos.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from prestamos.adapters.persistence.database import Base
from prestamos.domain.groups import GROUP_DESCRIPTION_MAX_LENGTH, GROUP_NAME_MAX_LENGTH
from prestamos.domain.invitations import InvitationStatus
from prestamos.domain.items import (
    IMAGE_URL_MAX_LENGTH,
    ITEM_DESCRIPTION_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ItemState,
)
from prestamos.domain.transfers import TransferKind, TransferStatus
from prestamos.domain.users import USERNAME_MAX_LENGTH

_STATUS_VALUES = ", ".join(f"'{status}'" for status in InvitationStatus)
_ITEM_STATE_VALUES = ", ".join(f"'{state}'" for state in ItemState)
_TRANSFER_STATUS_VALUES = ", ".join(f"'{status}'" for status in TransferStatus)
_TRANSFER_KIND_VALUES = ", ".join(f"'{kind}'" for kind in TransferKind)
_ACTIVE_TRANSFER_VALUES = ", ".join(f"'{status}'" for status in TransferStatus if status.is_active)
CATEGORY_SLUG_MAX_LENGTH = 40
CATEGORY_NAME_MAX_LENGTH = 40


class UserRecord(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    # Único: la base decide si dos registros simultáneos piden el mismo nombre.
    username: Mapped[str] = mapped_column(String(USERNAME_MAX_LENGTH), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class GroupRecord(Base):
    __tablename__ = "groups"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(GROUP_NAME_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(String(GROUP_DESCRIPTION_MAX_LENGTH))
    admin_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MembershipRecord(Base):
    """Una fila por miembro. La clave primaria compuesta impide una membresía duplicada,
    aunque dos aceptaciones lleguen al mismo tiempo."""

    __tablename__ = "memberships"

    group_id: Mapped[UUID] = mapped_column(ForeignKey("groups.id"), primary_key=True)
    # Índice propio: "los grupos de un usuario" busca por user_id, que no es la primera
    # columna de la clave primaria.
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class InvitationRecord(Base):
    __tablename__ = "invitations"
    __table_args__ = (
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="status"),
        # Índice único parcial: como mucho una invitación pendiente por usuario y grupo.
        # Las respondidas no cuentan, así se puede volver a invitar. Lo decide la base,
        # también cuando llegan dos invitaciones al mismo tiempo.
        Index(
            "uq_invitations_pending",
            "group_id",
            "invitee_id",
            unique=True,
            postgresql_where=text(f"status = '{InvitationStatus.PENDING}'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    group_id: Mapped[UUID] = mapped_column(ForeignKey("groups.id"))
    invitee_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    invited_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class CategoryRecord(Base):
    """El listado fijo de categorías (S-03). Lo carga la migración que crea la tabla."""

    __tablename__ = "categories"

    slug: Mapped[str] = mapped_column(String(CATEGORY_SLUG_MAX_LENGTH), primary_key=True)
    name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH))
    # El orden del listado: "Otra" va al final.
    position: Mapped[int] = mapped_column(SmallInteger, unique=True)


class ItemRecord(Base):
    __tablename__ = "items"
    __table_args__ = (CheckConstraint(f"state IN ({_ITEM_STATE_VALUES})", name="state"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    # Sin grupo (NULL), el objeto solo lo ve su dueño (S-04).
    group_id: Mapped[UUID | None] = mapped_column(ForeignKey("groups.id"), index=True)
    name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(String(ITEM_DESCRIPTION_MAX_LENGTH))
    category: Mapped[str] = mapped_column(ForeignKey("categories.slug"))
    image_url: Mapped[str | None] = mapped_column(String(IMAGE_URL_MAX_LENGTH))
    requires_approval: Mapped[bool] = mapped_column(Boolean)
    state: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Borrado lógico: con fecha, el objeto no existe para la app, pero su cadena de
    # custodia queda (RN-28).
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Cuándo lo reclamó el dueño (RN-24); se borra cuando el objeto vuelve a sus manos.
    reclaimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TransferRecord(Base):
    __tablename__ = "transfers"
    __table_args__ = (
        CheckConstraint(f"status IN ({_TRANSFER_STATUS_VALUES})", name="status"),
        CheckConstraint(f"kind IN ({_TRANSFER_KIND_VALUES})", name="kind"),
        # Una devolución (RN-25) va siempre al dueño, y sin pedirle su aprobación.
        CheckConstraint(
            "kind <> 'return' OR (requester_id = owner_id AND NOT needs_owner_approval)",
            name="return_to_owner",
        ),
        # Índice único parcial: como mucho un pedido en curso por objeto (RN-19a). Es el
        # respaldo del lock sobre el objeto (ver ADR 0006): la base lo garantiza igual.
        Index(
            "uq_transfers_active",
            "item_id",
            unique=True,
            postgresql_where=text(f"status IN ({_ACTIVE_TRANSFER_VALUES})"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    item_id: Mapped[UUID] = mapped_column(ForeignKey("items.id"))
    requester_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    holder_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    needs_owner_approval: Mapped[bool] = mapped_column(Boolean)
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    holder_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    owner_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(20), server_default=TransferKind.REQUEST.value)


class CustodyEventRecord(Base):
    """Un cambio de mano. La migración agrega un trigger que impide editarlo o borrarlo."""

    __tablename__ = "custody_events"
    __table_args__ = (Index("ix_custody_events_item_occurred", "item_id", "occurred_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    item_id: Mapped[UUID] = mapped_column(ForeignKey("items.id"))
    transfer_id: Mapped[UUID] = mapped_column(ForeignKey("transfers.id"))
    from_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    to_user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
