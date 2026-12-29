"""Piezas compartidas por los tests (pytest las llama «fixtures»)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.db.database import create_db_engine, upgrade_database
from app.main import app


@pytest.fixture
def engine(tmp_path) -> Engine:
    """Base de datos nueva en una carpeta temporal: nunca toca tus datos."""
    engine = create_db_engine(tmp_path / "test.db")
    upgrade_database(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine) -> Session:
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Aplicación arrancada con una base de datos temporal."""
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        yield client
