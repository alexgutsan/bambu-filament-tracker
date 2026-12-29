"""Conexión con SQLite y puesta al día de las tablas."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event

DB_FOLDER = Path(__file__).parent
DEFAULT_PATH = DB_FOLDER.parents[1] / "data" / "bambu-tracker.db"


def database_path() -> Path:
    """Dónde está el archivo de datos. Se puede cambiar con BAMBU_TRACKER_DB."""
    return Path(os.environ.get("BAMBU_TRACKER_DB", DEFAULT_PATH))


def create_db_engine(path: Path) -> Engine:
    """Prepara la conexión y crea la carpeta del archivo si no existe."""
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def configure_connection(connection, _record):
        # Las transacciones las abrimos nosotros en begin_transaction.
        connection.isolation_level = None
        # SQLite solo comprueba las relaciones entre tablas si se lo pedimos.
        connection.execute("PRAGMA foreign_keys = ON")

    @event.listens_for(engine, "begin")
    def begin_transaction(connection):
        # IMMEDIATE hace que las operaciones vayan de una en una. Así, un doble
        # clic en «descontar» no puede leer dos veces el mismo estado.
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


def upgrade_database(engine: Engine) -> None:
    """Aplica las migraciones pendientes. Si no hay ninguna, no cambia nada."""
    config = Config()
    config.set_main_option("script_location", str(DB_FOLDER / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
