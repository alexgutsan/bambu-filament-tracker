"""Cuándo se hizo por última vez cada revisión de la impresora."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "maintenance_done",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("printer_id", sa.Integer(), nullable=False),
        sa.Column("task", sa.String(), nullable=False),
        sa.Column("done_on", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(
            ["printer_id"], ["printers.id"], name=op.f("fk_maintenance_done_printer_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_maintenance_done")),
        sa.UniqueConstraint(
            "printer_id", "task", name=op.f("uq_maintenance_done_printer_id")
        ),
    )


def downgrade() -> None:
    op.drop_table("maintenance_done")
