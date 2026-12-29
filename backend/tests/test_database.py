import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import Engine, inspect
from sqlalchemy.exc import IntegrityError

from app.db.database import DB_FOLDER, create_db_engine, upgrade_database
from app.db.models import Base
from app.main import app


def test_las_migraciones_coinciden_con_los_modelos(engine):
    """Falla si cambiamos models.py y olvidamos crear la migración."""
    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_actualizar_dos_veces_no_cambia_nada(engine, tmp_path):
    upgrade_database(tmp_path / "test.db")


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE print_jobs SET result = 'otro'",
        "UPDATE print_jobs SET stock_status = 'otro'",
        "UPDATE job_usages SET grams = -1",
        "UPDATE job_usages SET job_id = 99",
    ],
)
def test_la_base_de_datos_rechaza_datos_imposibles(tmp_path, change):
    """Las migraciones recrean tablas: comprueba que no pierden sus reglas."""
    engine = migrated_from_0003(tmp_path / "datos.db")
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.exec_driver_sql(change)
    engine.dispose()


def test_la_migracion_suma_los_gramos_y_conserva_lo_demas(tmp_path):
    engine = migrated_from_0003(tmp_path / "datos.db")
    with engine.connect() as connection:
        usage = connection.exec_driver_sql("SELECT id, job_id, grams FROM job_usages")
        assert usage.all() == [(7, 5, 10650)]  # 100 + 1.5 + 5 g, en centésimas
        job = connection.exec_driver_sql("SELECT id, stock_status FROM print_jobs")
        assert job.all() == [(5, "applied")]
    engine.dispose()


def migrated_from_0003(path) -> Engine:
    """Una base de datos con la versión anterior y un trabajo, ya actualizada."""
    config = Config()
    config.set_main_option("script_location", str(DB_FOLDER / "migrations"))
    old = create_db_engine(path)
    with old.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0003")
        for sql in (
            "INSERT INTO printers VALUES (1, 'P2S', 'P2S', 'manual', '2026-01-01')",
            "INSERT INTO print_jobs VALUES (5, 1, 'x', 'Maceta', '2026-01-01',"
            " 'success', 'applied', '2026-01-01', NULL)",
            "INSERT INTO job_usages VALUES (7, 5, 'PLA Negro', NULL, 10000, 150, 500)",
        ):
            connection.exec_driver_sql(sql)
    old.dispose()
    upgrade_database(path)
    return create_db_engine(path)


def test_la_aplicacion_crea_su_base_de_datos_al_arrancar(tmp_path, monkeypatch):
    path = tmp_path / "carpeta nueva" / "datos.db"
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(path))

    # Con «with», TestClient ejecuta también el arranque y el cierre.
    with TestClient(app, base_url="http://localhost") as client:
        assert client.get("/api/health").status_code == 200

    engine = create_db_engine(path)
    assert "stock_ledger" in inspect(engine).get_table_names()
    engine.dispose()
