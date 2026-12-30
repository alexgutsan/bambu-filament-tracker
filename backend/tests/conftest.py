"""Piezas compartidas por los tests (pytest las llama «fixtures»)."""

import keyring
import pytest
from fastapi.testclient import TestClient
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app import language
from app.db.database import create_db_engine, upgrade_database
from app.main import app


class MemoryKeyring(KeyringBackend):
    """Sustituye al Administrador de credenciales de Windows."""

    priority = 1

    def __init__(self):
        super().__init__()
        self.saved = {}

    def get_password(self, service, username):
        return self.saved.get((service, username))

    def set_password(self, service, username, password):
        self.saved[service, username] = password

    def delete_password(self, service, username):
        if self.saved.pop((service, username), None) is None:
            raise PasswordDeleteError


# autouse: se aplica a todos los tests. Ninguno puede tocar tus credenciales.
@pytest.fixture(autouse=True)
def credentials():
    original = keyring.get_keyring()
    memory = MemoryKeyring()
    keyring.set_keyring(memory)
    yield memory
    keyring.set_keyring(original)


# Los tests comprueban los textos en español, sea cual sea el Windows que los pase.
@pytest.fixture(autouse=True)
def spanish(monkeypatch):
    monkeypatch.setattr(language, "_windows_language", lambda: "es")
    monkeypatch.setattr(language, "_current", "es")


@pytest.fixture
def engine(tmp_path) -> Engine:
    """Base de datos nueva en una carpeta temporal: nunca toca tus datos."""
    upgrade_database(tmp_path / "test.db")
    engine = create_db_engine(tmp_path / "test.db")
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
    with TestClient(app, base_url="http://localhost") as client:
        yield client
