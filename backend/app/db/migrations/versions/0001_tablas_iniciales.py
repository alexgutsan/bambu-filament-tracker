"""Tablas iniciales.

Los gramos y precios son enteros porque se guardan en centésimas (12.34 -> 1234).
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "printers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("connection_mode", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_printers")),
    )
    op.create_table(
        "spools",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("material", sa.String(), nullable=False),
        sa.Column("color_name", sa.String(), nullable=False),
        sa.Column("color_hex", sa.String(), nullable=False),
        sa.Column("brand", sa.String(), nullable=False),
        sa.Column("store", sa.String(), nullable=True),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("price", sa.Integer(), nullable=True),
        sa.Column("initial_grams", sa.Integer(), nullable=False),
        sa.Column("remaining_grams", sa.Integer(), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "initial_grams > 0", name=op.f("ck_spools_initial_grams_positive")
        ),
        sa.CheckConstraint("price >= 0", name=op.f("ck_spools_price_not_negative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_spools")),
    )
    op.create_table(
        "print_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("printer_id", sa.Integer(), nullable=False),
        sa.Column("external_job_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("finished_at", sa.DateTime(), nullable=False),
        sa.Column(
            "result",
            sa.Enum(
                "success",
                "failed",
                "cancelled",
                name="printresult",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "stock_status",
            sa.Enum(
                "pending",
                "applied",
                "reverted",
                name="stockstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["printer_id"], ["printers.id"], name=op.f("fk_print_jobs_printer_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_print_jobs")),
        sa.UniqueConstraint(
            "printer_id", "external_job_id", name=op.f("uq_print_jobs_printer_id")
        ),
    )
    op.create_table(
        "job_usages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("filament", sa.String(), nullable=False),
        sa.Column("spool_id", sa.Integer(), nullable=True),
        sa.Column("print_grams", sa.Integer(), nullable=False),
        sa.Column("purge_grams", sa.Integer(), nullable=False),
        sa.Column("waste_grams", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "print_grams >= 0 AND purge_grams >= 0 AND waste_grams >= 0",
            name=op.f("ck_job_usages_grams_not_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["job_id"], ["print_jobs.id"], name=op.f("fk_job_usages_job_id")
        ),
        sa.ForeignKeyConstraint(
            ["spool_id"], ["spools.id"], name=op.f("fk_job_usages_spool_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_job_usages")),
    )
    with op.batch_alter_table("job_usages", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_job_usages_job_id"), ["job_id"], unique=False
        )

    op.create_table(
        "stock_ledger",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("spool_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column(
            "type",
            sa.Enum(
                "initial",
                "consumption",
                "adjustment",
                "reversal",
                name="ledgertype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("delta_grams", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"], ["print_jobs.id"], name=op.f("fk_stock_ledger_job_id")
        ),
        sa.ForeignKeyConstraint(
            ["spool_id"], ["spools.id"], name=op.f("fk_stock_ledger_spool_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_ledger")),
    )
    with op.batch_alter_table("stock_ledger", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_stock_ledger_job_id"), ["job_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_stock_ledger_spool_id"), ["spool_id"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("stock_ledger", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_stock_ledger_spool_id"))
        batch_op.drop_index(batch_op.f("ix_stock_ledger_job_id"))

    op.drop_table("stock_ledger")
    with op.batch_alter_table("job_usages", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_job_usages_job_id"))

    op.drop_table("job_usages")
    op.drop_table("print_jobs")
    op.drop_table("spools")
    op.drop_table("printers")
