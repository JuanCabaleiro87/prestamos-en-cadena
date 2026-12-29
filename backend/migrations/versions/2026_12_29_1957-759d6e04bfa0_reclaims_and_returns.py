"""Reclamos y devoluciones.

Los objetos suman `reclaimed_at`, la marca de reclamado (RN-15, RN-24). Los traspasos
suman `kind`: la devolución al dueño (RN-25) es un traspaso de tipo `return`. Los que ya
existían son pedidos, y por eso la columna nace con `request` por defecto. Un `CHECK`
asegura que una devolución vaya siempre al dueño y sin pedirle su aprobación.

Revision ID: 759d6e04bfa0
Revises: a11600fde2aa
Create Date: 2026-12-29 19:57:41.421070
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# Identificadores de la revisión, que usa Alembic para ordenar las migraciones.
revision: str = "759d6e04bfa0"
down_revision: str | Sequence[str] | None = "a11600fde2aa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("items", sa.Column("reclaimed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "transfers",
        sa.Column("kind", sa.String(length=20), server_default="request", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_transfers_kind"), "transfers", "kind IN ('request', 'return')"
    )
    op.create_check_constraint(
        op.f("ck_transfers_return_to_owner"),
        "transfers",
        "kind <> 'return' OR (requester_id = owner_id AND NOT needs_owner_approval)",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_transfers_return_to_owner"), "transfers", type_="check")
    op.drop_constraint(op.f("ck_transfers_kind"), "transfers", type_="check")
    op.drop_column("transfers", "kind")
    op.drop_column("items", "reclaimed_at")
