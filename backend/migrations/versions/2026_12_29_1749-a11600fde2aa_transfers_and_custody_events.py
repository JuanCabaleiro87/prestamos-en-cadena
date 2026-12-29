"""Pedidos, cadena de custodia y borrado lógico de los objetos.

`transfers` guarda los pedidos, con un índice único parcial que permite un solo pedido en
curso por objeto (RN-19a). `custody_events` guarda los cambios de mano, y un trigger
impide editarlos o borrarlos (RN-28): la base lo garantiza aunque alguien escriba un
`UPDATE` a mano. `TRUNCATE` no dispara triggers de fila, así que los tests pueden vaciar
la tabla. Los objetos suman `deleted_at` para el borrado lógico.

Revision ID: a11600fde2aa
Revises: a8b9201b2c75
Create Date: 2026-12-29 17:49:22.977639
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# Identificadores de la revisión, que usa Alembic para ordenar las migraciones.
revision: str = "a11600fde2aa"
down_revision: str | Sequence[str] | None = "a8b9201b2c75"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# La función y el trigger que hacen inmutable la cadena de custodia (RN-28).
FORBID_CUSTODY_CHANGES = """
CREATE FUNCTION forbid_custody_changes() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'La cadena de custodia es inmutable: sus eventos no se editan ni se borran';
END;
$$ LANGUAGE plpgsql
"""
CUSTODY_EVENTS_IMMUTABLE = """
CREATE TRIGGER custody_events_immutable
BEFORE UPDATE OR DELETE ON custody_events
FOR EACH ROW EXECUTE FUNCTION forbid_custody_changes()
"""


def upgrade() -> None:
    op.create_table(
        "transfers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("requester_id", sa.Uuid(), nullable=False),
        sa.Column("holder_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("needs_owner_approval", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("holder_approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("owner_approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'completed', 'rejected', 'cancelled')",
            name=op.f("ck_transfers_status"),
        ),
        sa.ForeignKeyConstraint(
            ["closed_by"], ["users.id"], name=op.f("fk_transfers_closed_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["holder_id"], ["users.id"], name=op.f("fk_transfers_holder_id_users")
        ),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], name=op.f("fk_transfers_item_id_items")),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name=op.f("fk_transfers_owner_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["requester_id"], ["users.id"], name=op.f("fk_transfers_requester_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_transfers")),
    )
    op.create_index(op.f("ix_transfers_holder_id"), "transfers", ["holder_id"], unique=False)
    op.create_index(op.f("ix_transfers_owner_id"), "transfers", ["owner_id"], unique=False)
    op.create_index(op.f("ix_transfers_requester_id"), "transfers", ["requester_id"], unique=False)
    op.create_index(
        "uq_transfers_active",
        "transfers",
        ["item_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending', 'approved')"),
    )
    op.create_table(
        "custody_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("transfer_id", sa.Uuid(), nullable=False),
        sa.Column("from_user_id", sa.Uuid(), nullable=False),
        sa.Column("to_user_id", sa.Uuid(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["from_user_id"], ["users.id"], name=op.f("fk_custody_events_from_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["item_id"], ["items.id"], name=op.f("fk_custody_events_item_id_items")
        ),
        sa.ForeignKeyConstraint(
            ["to_user_id"], ["users.id"], name=op.f("fk_custody_events_to_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["transfer_id"], ["transfers.id"], name=op.f("fk_custody_events_transfer_id_transfers")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_custody_events")),
    )
    op.create_index(
        "ix_custody_events_item_occurred",
        "custody_events",
        ["item_id", "occurred_at"],
        unique=False,
    )
    op.execute(FORBID_CUSTODY_CHANGES)
    op.execute(CUSTODY_EVENTS_IMMUTABLE)
    op.add_column("items", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("items", "deleted_at")
    op.execute("DROP TRIGGER custody_events_immutable ON custody_events")
    op.execute("DROP FUNCTION forbid_custody_changes()")
    op.drop_index("ix_custody_events_item_occurred", table_name="custody_events")
    op.drop_table("custody_events")
    op.drop_index(
        "uq_transfers_active",
        table_name="transfers",
        postgresql_where=sa.text("status IN ('pending', 'approved')"),
    )
    op.drop_index(op.f("ix_transfers_requester_id"), table_name="transfers")
    op.drop_index(op.f("ix_transfers_owner_id"), table_name="transfers")
    op.drop_index(op.f("ix_transfers_holder_id"), table_name="transfers")
    op.drop_table("transfers")
