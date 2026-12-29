"""Impide modificar o borrar movimientos de stock."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Un «trigger» es una regla que la base de datos ejecuta sola. Estos dos
    # cancelan cualquier intento de cambiar o borrar un movimiento.
    for action in ("UPDATE", "DELETE"):
        op.execute(f"""
            CREATE TRIGGER stock_ledger_no_{action.lower()}
            BEFORE {action} ON stock_ledger
            BEGIN
                SELECT RAISE(ABORT, 'stock_ledger solo admite movimientos nuevos');
            END
        """)


def downgrade() -> None:
    op.execute("DROP TRIGGER stock_ledger_no_update")
    op.execute("DROP TRIGGER stock_ledger_no_delete")
