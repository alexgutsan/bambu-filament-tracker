"""Tests de las rutas: prueban la petición completa, como hace la interfaz."""

import pytest

SPOOL = {
    "material": "PLA",
    "color_name": "Negro",
    "color_hex": "#1a1a1a",
    "brand": "Bambu Lab",
    "store": "Tienda oficial",
    "purchase_date": "2026-12-01",
    "price": "19.99",
    "initial_grams": "1000.00",
}


@pytest.fixture
def spool(client) -> dict:
    response = client.post("/api/spools", json=SPOOL)
    assert response.status_code == 201
    return response.json()


def test_configurar_y_editar_la_impresora(client):
    assert client.get("/api/printers").json() == []

    created = client.post(
        "/api/printers",
        json={"name": " Taller ", "model": "P2S", "acquired_on": "2026-01-15"},
    )
    assert created.status_code == 201
    printer_id = created.json()["id"]
    client.put(
        f"/api/printers/{printer_id}",
        json={"name": "Salón", "model": "P2S", "acquired_on": "2026-01-15"},
    )

    assert client.get("/api/printers").json() == [
        {
            "id": printer_id,
            "name": "Salón",
            "model": "P2S",
            "acquired_on": "2026-01-15",
        }
    ]


def test_crear_una_bobina_guarda_todos_sus_datos(client, spool):
    expected = SPOOL | {
        "id": spool["id"],
        "remaining_grams": "1000.00",
        "is_archived": False,
        "job_count": 0,
        "color_key": "pla negro",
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
    response = client.post("/api/spools", json=SPOOL | change)

    assert response.status_code == 422
    assert client.get("/api/spools").json() == []


def test_editar_el_color_no_cambia_los_gramos(client, spool):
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
        (
            "PUT",
            "/api/printers/99",
            {"name": "X", "model": "P2S", "acquired_on": "2026-01-15"},
        ),
        ("PUT", "/api/spools/99", SPOOL),
        ("PUT", "/api/spools/99/archived", {"is_archived": True}),
        ("POST", "/api/spools/99/corrections", {"actual_grams": 1, "reason": "X"}),
        ("GET", "/api/spools/99/ledger", None),
        ("DELETE", "/api/spools/99", None),
        ("DELETE", "/api/jobs/99?return_grams=true", None),
    ],
)
def test_lo_que_no_existe_devuelve_404(client, method, path, body):
    response = client.request(method, path, json=body)

    assert response.status_code == 404
    assert "existe" in response.json()["detail"]


def test_cambiar_los_gramos_iniciales_cambia_tambien_los_que_quedan(client, spool):
    url = f"/api/spools/{spool['id']}"
    client.post(f"{url}/corrections", json={"actual_grams": 600, "reason": "Pesada"})

    updated = client.put(url, json=SPOOL | {"initial_grams": 750}).json()

    assert (updated["initial_grams"], updated["remaining_grams"]) == (
        "750.00",
        "350.00",
    )
    [last, *_] = client.get(f"{url}/ledger").json()
    assert last["delta_grams"] == "-250.00"

    # Se habían gastado 400 g: no pudo empezar con menos.
    refused = client.put(url, json=SPOOL | {"initial_grams": 300})
    assert refused.status_code == 409


def test_eliminar_una_bobina(client, spool):
    url = f"/api/spools/{spool['id']}"

    assert client.delete(url, params={"reason": "Humedad"}).status_code == 204

    assert client.get("/api/spools").json() == []
    assert client.put(url, json=SPOOL).status_code == 404
    assert client.delete(url).status_code == 404


# --- Protección frente a otras webs ---


def test_otra_web_no_puede_dar_ordenes(client):
    client.post(
        "/api/printers",
        json={"name": "Mi P2S", "model": "P2S", "acquired_on": "2026-01-15"},
    )
    order = "/api/printers/1/skip-pending"

    # Ni una web de fuera ni otro programa de este ordenador, en otro puerto.
    for origin in ("cross-site", "same-site"):
        refused = client.post(order, headers={"Sec-Fetch-Site": origin})
        assert refused.status_code == 403
    # Nuestra interfaz sí puede.
    accepted = client.post(order, headers={"Sec-Fetch-Site": "same-origin"})
    assert accepted.status_code == 204


def test_solo_responde_a_las_direcciones_de_este_ordenador(client):
    response = client.get("/api/spools", headers={"Host": "otra.example"})

    assert response.status_code == 400
