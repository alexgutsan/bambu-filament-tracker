"""Conexión con SQLite y puesta al día de las tablas."""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, event

DB_FOLDER = Path(__file__).parent
FILE_NAME = "bambu-tracker.db"


def database_path() -> Path:
    """Dónde está el archivo de datos. Se puede cambiar con BAMBU_TRACKER_DB."""
    if chosen := os.environ.get("BAMBU_TRACKER_DB"):
        return Path(chosen)
    # PyInstaller añade «frozen» al programa ya empaquetado. Sus datos van en la
    # carpeta que Windows reserva para ello: al cambiar el programa por una
    # versión nueva, siguen ahí.
    if getattr(sys, "frozen", False):
        return Path(os.environ["LOCALAPPDATA"]) / "Bambu Tracker" / FILE_NAME
    # Mientras se desarrolla, dentro del proyecto: así las pruebas de código
    # nuevo no tocan el inventario del programa.
    return DB_FOLDER.parents[1] / "data" / FILE_NAME


def create_db_engine(path: Path, foreign_keys: bool = True) -> Engine:
    """Prepara la conexión y crea la carpeta del archivo si no existe.

    `foreign_keys` hace que SQLite compruebe las relaciones entre tablas, por
    ejemplo que un consumo pertenezca a un trabajo que existe.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def configure_connection(connection, _record):
        # Las transacciones las abrimos nosotros en begin_transaction.
        connection.isolation_level = None
        connection.execute(f"PRAGMA foreign_keys = {'ON' if foreign_keys else 'OFF'}")

    @event.listens_for(engine, "begin")
    def begin_transaction(connection):
        # IMMEDIATE hace que las operaciones vayan de una en una. Así, un doble
        # clic en «descontar» no puede leer dos veces el mismo estado.
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    return engine


def _alembic_config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(DB_FOLDER / "migrations"))
    return config


def needs_upgrade(path: Path) -> bool:
    """Si a una base de datos que ya existe le faltan migraciones."""
    engine = create_db_engine(path)
    try:
        with engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()
    return current != ScriptDirectory.from_config(_alembic_config()).get_current_head()


def upgrade_database(path: Path) -> None:
    """Aplica las migraciones pendientes. Si no hay ninguna, no cambia nada.

    Para cambiar una tabla, SQLite obliga a crearla de nuevo y borrar la antigua.
    Durante ese momento hay relaciones que no apuntan a nada: por eso se
    comprueban al final y no a cada paso. Si algo falla, se deshace todo.
    """
    config = _alembic_config()
    engine = create_db_engine(path, foreign_keys=False)
    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                raise RuntimeError("La migración ha dejado datos sin relacionar.")
    finally:
        engine.dispose()
