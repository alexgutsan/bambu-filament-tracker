"""Fecha de estreno de la impresora e historial de cada revisión."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

UNIQUE = "uq_maintenance_done_printer_id"


def upgrade() -> None:
    op.add_column("printers", sa.Column("acquired_on", sa.Date(), nullable=True))
    # Antes solo cabía una fecha por revisión. Ahora, una por día.
    with op.batch_alter_table("maintenance_done") as table:
        table.drop_constraint(op.f(UNIQUE), type_="unique")
        table.create_unique_constraint(op.f(UNIQUE), ["printer_id", "task", "done_on"])


def downgrade() -> None:
    # Solo cabe una fecha por revisión: se conserva la última.
    op.execute(
        "DELETE FROM maintenance_done WHERE EXISTS (SELECT 1 FROM maintenance_done "
        "AS newer WHERE newer.printer_id = maintenance_done.printer_id AND "
        "newer.task = maintenance_done.task AND "
        "newer.done_on > maintenance_done.done_on)"
    )
    with op.batch_alter_table("maintenance_done") as table:
        table.drop_constraint(op.f(UNIQUE), type_="unique")
        table.create_unique_constraint(op.f(UNIQUE), ["printer_id", "task"])
    op.drop_column("printers", "acquired_on")
