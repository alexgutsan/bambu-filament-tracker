"""Tests de las rutas: prueban la petición completa, como hace la interfaz."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

SPOOL = {
    "material": "PLA",
    "color_name": "Negro",
    "color_hex": "#1a1a1a",
    "brand": "Bambu Lab",
    "store": "Tienda oficial",
    "purchase_date": "2026-12-01",
    "price": "19.99",
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Aplicación arrancada con una base de datos temporal."""
    monkeypatch.setenv("BAMBU_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        yield client


@pytest.fixture
def spool(client) -> dict:
    response = client.post("/api/spools", json=SPOOL | {"initial_grams": "1000"})
    assert response.status_code == 201
    return response.json()


def test_configurar_y_editar_la_impresora(client):
    assert client.get("/api/printers").json() == []

    created = client.post("/api/printers", json={"name": " Taller ", "model": "P2S"})
    assert created.status_code == 201
    printer_id = created.json()["id"]
    client.put(f"/api/printers/{printer_id}", json={"name": "Salón", "model": "P2S"})

    assert client.get("/api/printers").json() == [
        {
            "id": printer_id,
            "name": "Salón",
            "model": "P2S",
            "connection_mode": "manual",
        }
    ]


def test_crear_una_bobina_guarda_todos_sus_datos(client, spool):
    expected = SPOOL | {
        "id": spool["id"],
        "initial_grams": "1000.00",
        "remaining_grams": "1000.00",
        "is_archived": False,
    }

    assert client.get("/api/spools").json() == [expected]


@pytest.mark.parametrize(
    "change",
    [
        {"initial_grams": 0},
        {"initial_grams": -5},
        {"initial_grams": "10.123"},
        {"material": "   "},
        {"color_hex": "negro"},
        {"price": -1},
    ],
)
def test_rechaza_datos_no_validos(client, change):
    response = client.post("/api/spools", json=SPOOL | {"initial_grams": 1000} | change)

    assert response.status_code == 422
    assert client.get("/api/spools").json() == []


def test_editar_una_bobina_no_cambia_sus_gramos(client, spool):
    # Aunque alguien envíe remaining_grams, se ignora: solo cambia con movimientos.
    data = SPOOL | {"color_name": "Rojo", "store": None, "remaining_grams": 5}

    updated = client.put(f"/api/spools/{spool['id']}", json=data).json()

    assert (updated["color_name"], updated["store"]) == ("Rojo", None)
    assert updated["remaining_grams"] == "1000.00"


def test_corregir_los_gramos_queda_en_el_historial(client, spool):
    url = f"/api/spools/{spool['id']}"

    response = client.post(
        f"{url}/corrections", json={"actual_grams": "812.5", "reason": "Pesada"}
    )

    assert response.json()["remaining_grams"] == "812.50"
    movements = client.get(f"{url}/ledger").json()
    assert [(m["type"], m["delta_grams"], m["note"]) for m in movements] == [
        ("adjustment", "-187.50", "Pesada"),
        ("initial", "1000.00", "Alta de la bobina"),
    ]


def test_archivar_y_recuperar(client, spool):
    url = f"/api/spools/{spool['id']}/archived"

    assert client.put(url, json={"is_archived": True}).json()["is_archived"] is True
    assert client.put(url, json={"is_archived": False}).json()["is_archived"] is False


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("PUT", "/api/printers/99", {"name": "X", "model": "P2S"}),
        ("PUT", "/api/spools/99", SPOOL),
        ("PUT", "/api/spools/99/archived", {"is_archived": True}),
        ("POST", "/api/spools/99/corrections", {"actual_grams": 1, "reason": "X"}),
        ("GET", "/api/spools/99/ledger", None),
    ],
)
def test_lo_que_no_existe_devuelve_404(client, method, path, body):
    response = client.request(method, path, json=body)

    assert response.status_code == 404
    assert "existe" in response.json()["detail"]
