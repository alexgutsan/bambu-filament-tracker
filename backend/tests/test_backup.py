"""Tests de guardar y restaurar una copia de los datos."""

import sqlite3
import sys
from contextlib import closing

import pytest
from alembic import command
from alembic.config import Config

from app.api import backup
from app.db.backup import open_database
from app.db.database import (
    DB_FOLDER,
    create_db_engine,
    database_path,
    needs_upgrade,
)

URL = "/api/backup"
SPOOL = {
    "material": "PLA",
    "color_name": "Negro",
    "color_hex": "#1a1a1a",
    "brand": "Bambu Lab",
    "initial_grams": 1000,
}


def colors(client) -> list[str]:
    return [spool["color_name"] for spool in client.get("/api/spools").json()]


def edited(tmp_path, content: bytes, sql: str) -> bytes:
    """Una copia modificada a mano."""
    path = tmp_path / "editada.db"
    path.write_bytes(content)
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(sql)
    return path.read_bytes()


def test_guardar_y_restaurar(client, tmp_path):
    client.post("/api/spools", json=SPOOL)
    saved = client.get(URL)
    assert saved.headers["content-disposition"].startswith("attachment; filename=")

    client.delete("/api/spools/1")
    client.post("/api/spools", json=SPOOL | {"color_name": "Rojo"})
    assert colors(client) == ["Rojo"]

    restored = client.post(URL, content=saved.content)
    assert restored.status_code == 200
    assert colors(client) == ["Negro"]
    # La aplicación sigue funcionando sin reiniciarla.
    client.post("/api/spools", json=SPOOL | {"color_name": "Azul"})
    assert colors(client) == ["Azul", "Negro"]

    # Lo que había antes también se puede recuperar.
    previous = (tmp_path / restored.json()["previous"]).read_bytes()
    client.post(URL, content=previous)
    assert colors(client) == ["Rojo"]


def old_database(path, revision: str) -> None:
    """Crea una base de datos como la de una versión anterior."""
    config = Config()
    config.set_main_option("script_location", str(DB_FOLDER / "migrations"))
    engine = create_db_engine(path, foreign_keys=False)
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)
    engine.dispose()


def test_una_copia_antigua_se_pone_al_dia(client, tmp_path):
    path = tmp_path / "antigua.db"
    old_database(path, "0005")

    assert client.post(URL, content=path.read_bytes()).status_code == 200
    assert client.get("/api/job-groups").json() == []


def test_al_actualizar_se_guarda_una_copia(tmp_path):
    path = tmp_path / "datos" / "test.db"

    def copies() -> list:
        return list(path.parent.glob("antes-de-actualizar-*.db"))

    open_database(path)  # La primera vez no hay nada que guardar.
    assert copies() == []
    path.unlink()

    old_database(path, "0005")
    open_database(path)
    assert not needs_upgrade(path)
    [copy] = copies()
    assert needs_upgrade(copy)  # La copia se queda como estaba.

    open_database(path)  # Ya está al día: no hace otra.
    assert len(copies()) == 1


def test_donde_se_guardan_los_datos(monkeypatch, tmp_path):
    monkeypatch.delenv("BAMBU_TRACKER_DB", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert database_path().parent.name == "data"  # Durante el desarrollo.

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert database_path() == tmp_path / "Bambu Tracker" / "bambu-tracker.db"


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE alembic_version",
        "DELETE FROM alembic_version",
        "DROP TRIGGER stock_ledger_no_update",
        "DROP TABLE spools",
        "CREATE TRIGGER extra AFTER INSERT ON spools BEGIN DELETE FROM spools; END",
    ],
)
def test_rechaza_copias_alteradas(client, tmp_path, sql):
    client.post("/api/spools", json=SPOOL)
    content = edited(tmp_path, client.get(URL).content, sql)
    assert client.post(URL, content=content).status_code == 409
    assert colors(client) == ["Negro"]
    assert not list(tmp_path.glob("antes-de-restaurar-*"))


def test_rechaza_archivos_que_no_son_una_copia(client, tmp_path, monkeypatch):
    client.post("/api/spools", json=SPOOL)
    content = client.get(URL).content
    for wrong in (b"", b"hola", content[: len(content) // 2]):
        assert client.post(URL, content=wrong).status_code == 409

    newer = edited(tmp_path, content, "UPDATE alembic_version SET version_num='9999'")
    assert "más nueva" in client.post(URL, content=newer).json()["detail"]

    monkeypatch.setattr(backup, "MAX_BYTES", 10)
    assert "grande" in client.post(URL, content=content).json()["detail"]
    assert colors(client) == ["Negro"]


def test_la_copia_no_lleva_el_acceso_a_bambu_lab(client, credentials):
    credentials.set_password("Bambu Tracker", "pase de Bambu Lab 1", "pase-de-prueba")
    assert b"pase-de-prueba" not in client.get(URL).content
