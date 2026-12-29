"""Grupos de trabajos: varias impresiones que forman una misma cosa."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_groups",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_job_groups")),
    )
    # En SQL directo, SQLite añade la columna sin tener que recrear la tabla.
    op.execute(
        "ALTER TABLE print_jobs ADD COLUMN group_id INTEGER "
        "CONSTRAINT fk_print_jobs_group_id REFERENCES job_groups (id)"
    )


def downgrade() -> None:
    # Se quita por nombre la relación: SQLite no borra una columna que la tiene.
    with op.batch_alter_table("print_jobs") as table:
        table.drop_constraint(op.f("fk_print_jobs_group_id"), type_="foreignkey")
        table.drop_column("group_id")
    op.drop_table("job_groups")
