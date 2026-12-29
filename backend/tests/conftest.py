"""Piezas compartidas por los tests (pytest las llama «fixtures»)."""

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.db.database import create_db_engine, upgrade_database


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
