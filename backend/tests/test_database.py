from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.db.database import create_db_engine, upgrade_database
from app.db.models import Base
from app.main import app


def test_las_migraciones_coinciden_con_los_modelos(engine):
    """Falla si cambiamos models.py y olvidamos crear la migración."""
    with engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, Base.metadata) == []


def test_actualizar_dos_veces_no_cambia_nada(engine):
    upgrade_database(engine)


def test_la_aplicacion_crea_su_base_de_datos_al_arrancar(tmp_path, monkeypatch):
    path = tmp_path / "carpeta nueva" / "datos.db"
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(path))

    # Con «with», TestClient ejecuta también el arranque y el cierre.
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200

    engine = create_db_engine(path)
    assert "stock_ledger" in inspect(engine).get_table_names()
    engine.dispose()
