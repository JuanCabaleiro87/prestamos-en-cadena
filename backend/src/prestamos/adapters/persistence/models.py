"""Modelos de SQLAlchemy: cómo se guardan las entidades en PostgreSQL.

Son distintos de las entidades del dominio a propósito: el dominio no conoce SQLAlchemy,
y cada repositorio traduce entre los dos.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from prestamos.adapters.persistence.database import Base
from prestamos.domain.users import USERNAME_MAX_LENGTH


class UserRecord(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    # Único: la base decide si dos registros simultáneos piden el mismo nombre.
    username: Mapped[str] = mapped_column(String(USERNAME_MAX_LENGTH), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
