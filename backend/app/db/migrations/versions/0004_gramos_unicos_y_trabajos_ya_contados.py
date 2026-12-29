"""Un solo dato de gramos por filamento, su color, y trabajos ya contados.

Antes se guardaban por separado impresión, purga y desecho. Ahora solo importa
su suma, que es lo que sale de la bobina.
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Primero se añade la columna vacía, luego se rellena con la suma y al final
    # se hace obligatoria y se quitan las tres antiguas.
    with op.batch_alter_table("job_usages") as batch_op:
        batch_op.add_column(sa.Column("color_hex", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("grams", sa.Integer(), nullable=True))
    op.execute("UPDATE job_usages SET grams = print_grams + purge_grams + waste_grams")
    # Al recrear la tabla, Alembic no copia las reglas CHECK: la antigua
    # desaparece y hay que indicar la nueva.
    with op.batch_alter_table("job_usages") as batch_op:
        batch_op.alter_column("grams", existing_type=sa.Integer(), nullable=False)
        batch_op.drop_column("print_grams")
        batch_op.drop_column("purge_grams")
        batch_op.drop_column("waste_grams")
        batch_op.create_check_constraint(
            op.f("ck_job_usages_grams_not_negative"), "grams >= 0"
        )

    # Añade «skipped» a los estados permitidos. La regla del resultado no
    # cambia, pero también hay que repetirla para no perderla.
    with op.batch_alter_table("print_jobs") as batch_op:
        batch_op.create_check_constraint(
            op.f("ck_print_jobs_printresult"),
            "result IN ('success', 'failed', 'cancelled')",
        )
        batch_op.create_check_constraint(
            op.f("ck_print_jobs_stockstatus"),
            "stock_status IN ('pending', 'applied', 'reverted', 'skipped')",
        )


def downgrade() -> None:
    raise NotImplementedError(
        "La suma no se puede volver a separar: recupera una copia de los datos."
    )
