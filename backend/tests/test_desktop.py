"""Tests del arranque como programa. Ninguno abre ventanas."""

import httpx2 as httpx
import pytest
from alembic.util import CommandError

from app import desktop


@pytest.fixture
def errors(monkeypatch) -> list[str]:
    """Mensajes que se mostrarían, sin abrir ninguna ventana."""
    errors = []
    monkeypatch.setattr(desktop, "show_error", errors.append)
    monkeypatch.setattr(desktop, "is_first", lambda: True)
    monkeypatch.setattr(desktop.webview, "start", lambda **_: pytest.fail("ventana"))
    return errors


def test_el_servidor_arranca_y_se_para(monkeypatch, tmp_path):
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(tmp_path / "test.db"))
    server = desktop.Server()
    server.start()
    assert httpx.get(f"{server.url}/api/spools").json() == []

    server.stop()
    with pytest.raises(httpx.ConnectError):
        httpx.get(server.url)


def test_solo_se_abre_una_vez():
    name = "Local\\BambuTrackerTest"
    assert desktop.is_first(name)
    assert not desktop.is_first(name)


def test_datos_de_una_version_mas_nueva(monkeypatch, errors):
    def fail(_path):
        raise CommandError("Can't locate revision identified by '9999'")

    monkeypatch.setattr(desktop, "open_database", fail)
    desktop.main()
    assert "versión más nueva" in errors[0]


def test_datos_danados(monkeypatch, tmp_path, errors):
    path = tmp_path / "test.db"
    path.write_bytes(b"esto no es una base de datos" * 100)
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(path))
    desktop.main()
    assert str(path) in errors[0]


def test_sin_webview2_se_explica(errors):
    assert desktop.check_renderer("edgechromium")
    assert not desktop.check_renderer("mshtml")
    assert "WebView2" in errors[0]
