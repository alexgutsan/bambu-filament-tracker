"""Tests de servir la interfaz compilada desde Python."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.frontend import serve_frontend


@pytest.fixture
def folder(tmp_path):
    """Una interfaz compilada de mentira, con un secreto fuera de su carpeta."""
    (tmp_path / "secreto.txt").write_text("secreto")
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<title>Bambu Tracker</title>")
    (folder / "assets" / "index.js").write_text("1")
    return folder


def build(folder) -> TestClient:
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return "ok"

    serve_frontend(app, folder)
    return TestClient(app)


def test_sirve_la_interfaz_y_las_rutas(folder):
    client = build(folder)
    page = client.get("/")
    assert "Bambu Tracker" in page.text
    assert page.headers["cache-control"] == "no-cache"
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    script = client.get("/assets/index.js")
    assert script.headers["content-type"].startswith("text/javascript")
    assert client.get("/api/health").json() == "ok"
    assert client.get("/api/otra").status_code == 404


def test_no_sirve_nada_fuera_de_su_carpeta(folder):
    client = build(folder)
    for path in ("/../secreto.txt", "/%2e%2e/secreto.txt", "/..%5csecreto.txt"):
        assert client.get(path).status_code == 404


def test_sin_compilar_solo_hay_rutas(tmp_path):
    client = build(tmp_path / "no-existe")
    assert client.get("/").status_code == 404
    assert client.get("/api/health").json() == "ok"
