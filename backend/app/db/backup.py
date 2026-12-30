"""Copias de seguridad de la base de datos: guardar y restaurar.

Se usa la función de copia de SQLite en lugar de copiar el archivo: funciona con
la aplicación en marcha y nunca deja una copia a medias.
"""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic.util import CommandError

from app.db.database import needs_upgrade, upgrade_database
from app.domain.consumption import StockError
from app.language import t

NOT_A_BACKUP = (
    "Este archivo no es una copia de Bambu Tracker o está dañado.",
    "This file is not a Bambu Tracker backup, or it is damaged.",
)


def create_backup(path: Path) -> bytes:
    """Devuelve el contenido de una copia de la base de datos."""
    with closing(sqlite3.connect(path)) as source:
        with closing(sqlite3.connect(":memory:")) as copy:
            source.backup(copy)
            return copy.serialize()


def restore_backup(path: Path, content: bytes) -> str:
    """Sustituye los datos por los de una copia.

    Todo se comprueba antes en un archivo temporal: si la copia no sirve, los
    datos no se tocan. Devuelve el nombre del archivo donde queda lo que había.
    """
    with TemporaryDirectory() as folder:
        candidate = Path(folder) / "copia.db"
        candidate.write_bytes(content)
        try:
            _check_file(candidate)
            upgrade_database(candidate)  # Una copia antigua se pone al día.
        except CommandError:
            # Alembic no conoce su última migración: es de una versión posterior.
            raise StockError(
                t(
                    "Esta copia es de una versión más nueva de Bambu Tracker.",
                    "This backup is from a newer version of Bambu Tracker.",
                )
            ) from None
        except Exception:
            raise StockError(t(*NOT_A_BACKUP)) from None
        if _structure(candidate) != _structure(path):
            raise StockError(t(*NOT_A_BACKUP))

        previous = _keep_copy(path, t("antes-de-restaurar", "before-restoring"))
        _copy(candidate, path)
    return previous.name


def open_database(path: Path) -> None:
    """Pone al día la base de datos, o la crea la primera vez.

    Si hay que cambiar sus tablas, guarda antes una copia.
    """
    if path.exists() and needs_upgrade(path):
        _keep_copy(path, t("antes-de-actualizar", "before-updating"))
    upgrade_database(path)


def _keep_copy(path: Path, name: str) -> Path:
    """Guarda una copia junto a la base de datos, antes de un cambio grande."""
    copy = path.with_name(f"{name}-{datetime.now():%Y-%m-%d-%H%M%S-%f}.db")
    _copy(path, copy)
    return copy


def _copy(source_path: Path, target_path: Path) -> None:
    with closing(sqlite3.connect(source_path)) as source:
        with closing(sqlite3.connect(target_path)) as target:
            source.backup(target)


def _check_file(path: Path) -> None:
    """Falla si no es una base de datos sana creada por esta aplicación."""
    with closing(sqlite3.connect(path)) as connection:
        [result] = connection.execute("PRAGMA integrity_check").fetchone()
        # Sin esta comprobación, un archivo vacío pasaría por una copia sin datos.
        version = connection.execute("SELECT version_num FROM alembic_version")
        if result != "ok" or version.fetchone() is None:
            raise ValueError(t(*NOT_A_BACKUP))


def _structure(path: Path) -> set[tuple[str, str, str]]:
    """Tablas y reglas de una base de datos, para comparar dos.

    De las reglas se mira también el texto: son las que impiden cambiar los
    movimientos de stock.
    """
    with closing(sqlite3.connect(path)) as connection:
        rows = connection.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
    return {
        (type_, name, " ".join(sql.split()) if type_ in ("trigger", "view") else "")
        for type_, name, sql in rows
    }
