"""Modelos de SQLAlchemy: cómo se guardan las entidades en PostgreSQL.

Son distintos de las entidades del dominio a propósito: el dominio no conoce SQLAlchemy,
y cada repositorio traduce entre los dos.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from prestamos.adapters.persistence.database import Base
from prestamos.domain.groups import GROUP_DESCRIPTION_MAX_LENGTH, GROUP_NAME_MAX_LENGTH
from prestamos.domain.invitations import InvitationStatus
from prestamos.domain.users import USERNAME_MAX_LENGTH

_STATUS_VALUES = ", ".join(f"'{status}'" for status in InvitationStatus)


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
