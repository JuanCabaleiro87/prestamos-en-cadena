"""Categorías (con su listado fijo) y objetos.

La migración carga las categorías de S-03: el listado vive acá y no en el código, así
esta migración da siempre el mismo resultado. Para cambiarlo, otra migración.
Los objetos guardan su estado (RN-14) desde ahora, aunque en este cambio todos están
disponibles.

Revision ID: a8b9201b2c75
Revises: 4acd9c864c53
Create Date: 2026-12-28 17:22:08.172006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# Identificadores de la revisión, que usa Alembic para ordenar las migraciones.
revision: str = "a8b9201b2c75"
down_revision: str | Sequence[str] | None = "4acd9c864c53"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (slug, nombre) en el orden del listado, con "Otra" al final (S-03).
CATEGORIES = (
    ("libros", "Libros"),
    ("juegos-de-mesa", "Juegos de mesa"),
    ("videojuegos", "Videojuegos"),
    ("peliculas-y-series", "Películas y series"),
    ("musica", "Música"),
    ("herramientas", "Herramientas"),
    ("electronica", "Electrónica"),
    ("cocina", "Cocina"),
    ("deportes", "Deportes"),
    ("camping-y-viajes", "Camping y viajes"),
    ("ropa-y-disfraces", "Ropa y disfraces"),
    ("otra", "Otra"),
)


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("slug", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_categories")),
        sa.UniqueConstraint("position", name=op.f("uq_categories_position")),
    )
    categories = sa.table("categories", sa.column("slug"), sa.column("name"), sa.column("position"))
    op.bulk_insert(
        categories,
        [
            {"slug": slug, "name": name, "position": position}
            for position, (slug, name) in enumerate(CATEGORIES, start=1)
        ],
    )
    op.create_table(
        "items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("group_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=True),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("requires_approval", sa.Boolean(), nullable=False),
        sa.Column("state", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "state IN ('available', 'lent', 'in_transfer')", name=op.f("ck_items_state")
        ),
        sa.ForeignKeyConstraint(
            ["category"], ["categories.slug"], name=op.f("fk_items_category_categories")
        ),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], name=op.f("fk_items_group_id_groups")),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name=op.f("fk_items_owner_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_items")),
    )
    op.create_index(op.f("ix_items_group_id"), "items", ["group_id"], unique=False)
    op.create_index(op.f("ix_items_owner_id"), "items", ["owner_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_items_owner_id"), table_name="items")
    op.drop_index(op.f("ix_items_group_id"), table_name="items")
    op.drop_table("items")
    op.drop_table("categories")
