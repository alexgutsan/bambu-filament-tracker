"""Alembic ejecuta este archivo para crear o aplicar migraciones."""

from alembic import context
from sqlalchemy.types import TypeDecorator

from app.db.database import create_db_engine, database_path
from app.db.models import Base


def render_item(kind, item, _context):
    """Escribe nuestros tipos como tipos normales de SQLAlchemy.

    Así las migraciones antiguas no dependen de app/db/types.py.
    """
    if kind == "type" and isinstance(item, TypeDecorator):
        return f"sa.{item.impl!r}"
    return False  # Para lo demás, el comportamiento normal de Alembic.


def run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_item=render_item,
        # SQLite apenas permite modificar tablas: Alembic las recrea si hace falta.
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


# La aplicación pasa su conexión; desde la terminal se abre una nueva.
connection = context.config.attributes.get("connection")
if connection is not None:
    run(connection)
else:
    with create_db_engine(
        database_path(), foreign_keys=False
    ).begin() as new_connection:
        run(new_connection)
