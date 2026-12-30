"""Cuántas veces se imprimió cada trabajo."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # En SQL directo, SQLite añade la columna sin tener que recrear la tabla.
    op.execute(
        "ALTER TABLE print_jobs ADD COLUMN times INTEGER NOT NULL DEFAULT 1 "
        "CONSTRAINT ck_print_jobs_times_positive CHECK (times >= 1)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE print_jobs DROP COLUMN times")
