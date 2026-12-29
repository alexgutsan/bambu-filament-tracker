"""Tests de la conexión con Bambu Lab, con una nube simulada.

Ninguno sale a internet ni usa una cuenta real.
"""

import httpx2 as httpx
import pytest

from app.connectors import bambu_cloud, token_store
from app.connectors.color_names import color_name

EMAIL = "persona@example.com"
TOKEN = "pase-de-prueba"


def task(id_: int, **changes) -> dict:
    """Un trabajo con la forma que envía Bambu Lab."""
    return {
        "id": id_,
        "title": f"Pieza {id_}",
        "startTime": "2026-12-20T10:00:00Z",
        "endTime": "2026-12-20T12:00:00Z",
        "status": 2,
        "weight": 4.02,
        "amsDetailMapping": [
            {"filamentType": "PLA", "targetColor": "FFFFFFFF", "weight": 4.02}
        ],
    } | changes


class FakeCloud:
    """Responde como la nube: páginas, del trabajo más nuevo al más antiguo."""

    def __init__(self):
        self.tasks = [task(1)]
        self.status = 200
        self.page_size = 100
        self.requests: list[httpx.Request] = []

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            # Repite lo recibido: comprueba que nunca llega a nuestros mensajes.
            return httpx.Response(self.status, content=request.content)
        if request.url.path == bambu_cloud.SEND_CODE:
            return httpx.Response(200)
        if request.url.path == bambu_cloud.LOGIN:
            return httpx.Response(200, json={"accessToken": TOKEN})
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        after = int(request.url.params.get("after", 10**9))
        older = sorted(
            (t for t in self.tasks if t["id"] < after), key=lambda t: -t["id"]
        )
        page = {"total": len(self.tasks), "hits": older[: self.page_size]}
        return httpx.Response(200, json=page)


@pytest.fixture
def cloud(monkeypatch) -> FakeCloud:
    fake = FakeCloud()
    monkeypatch.setattr(
        bambu_cloud,
        "_open_client",
        lambda: httpx.Client(
            base_url=bambu_cloud.API, transport=httpx.MockTransport(fake.answer)
        ),
    )
    return fake


@pytest.fixture
def connected(client, cloud):
    """La aplicación con una impresora y la cuenta conectada."""
    client.post(
        "/api/printers",
        json={"name": "Mi P2S", "model": "P2S", "acquired_on": "2026-01-15"},
    )
    assert client.post("/api/bambu/code", json={"email": EMAIL}).status_code == 204
    response = client.post("/api/bambu/login", json={"email": EMAIL, "code": "123456"})
    assert response.status_code == 204
    return client


def fetch(client):
    return client.post("/api/printers/1/import")


def is_connected(client) -> bool:
    return client.get("/api/bambu").json()["connected"]


def test_conectar_guarda_solo_el_pase_y_en_windows(connected, credentials, tmp_path):
    assert connected.get("/api/bambu").json() == {"connected": True}  # Sin el pase.
    assert list(credentials.saved.values()) == [TOKEN]
    # Ni el pase, ni el correo, ni el código llegan a la base de datos.
    fetch(connected)
    content = b"".join(file.read_bytes() for file in tmp_path.glob("test.db*"))
    for secret in (TOKEN, EMAIL, "123456"):
        assert secret.encode() not in content

    connected.delete("/api/bambu")
    assert credentials.saved == {}
    assert not is_connected(connected)
    assert connected.delete("/api/bambu").status_code == 204  # Ya no había nada.


def test_un_pase_largo_se_guarda_en_trozos(credentials):
    token_store.save_token("a" * 2500)
    assert token_store.read_token() == "a" * 2500
    assert max(len(piece) for piece in credentials.saved.values()) == 1000

    token_store.save_token("corto")  # No deja restos del anterior.
    assert token_store.read_token() == "corto"
    token_store.delete_token()
    assert (token_store.read_token(), credentials.saved) == (None, {})


def test_trae_los_trabajos_sin_descontar(connected):
    response = fetch(connected)

    assert response.json() == {"created": 1, "already_imported": 0, "left_out": 0}
    [job] = connected.get("/api/jobs").json()
    assert (job["name"], job["stock_status"]) == ("Pieza 1", "pending")
    [usage] = job["usages"]
    assert (usage["filament"], usage["color_hex"]) == ("PLA Blanco", "#ffffff")
    assert usage["grams"] == "4.02"


def test_trae_todas_las_paginas_y_no_duplica(connected, cloud):
    cloud.page_size = 20
    cloud.tasks = [task(id_) for id_ in range(1, 51)]

    assert fetch(connected).json()["created"] == 50
    assert fetch(connected).json() == {
        "created": 0,
        "already_imported": 50,
        "left_out": 0,
    }
    assert len(connected.get("/api/jobs").json()) == 50


def test_avisa_de_los_que_no_se_pueden_traer(connected, cloud):
    cloud.tasks = [
        task(1),
        task(2, status=1),  # En curso
        task(3, endTime=None),  # Incompleto
        task(4, status=3, amsDetailMapping=None, title=None),
    ]

    assert fetch(connected).json() == {
        "created": 2,
        "already_imported": 0,
        "left_out": 2,
    }
    failed = next(
        j for j in connected.get("/api/jobs").json() if j["result"] == "failed"
    )
    # Sin detalle de filamentos se conserva el total.
    assert (failed["name"], failed["total_grams"]) == ("Sin nombre", "4.02")


def durations(client) -> dict[str, int | None]:
    jobs = client.get("/api/jobs").json()
    return {job["name"]: job["duration_minutes"] for job in jobs}


def test_cuanto_tardo_cada_trabajo(connected, cloud):
    cloud.tasks = [
        task(1),
        task(2, status=3, startTime="2026-12-20T11:15:00Z"),
        task(3, startTime=None),
        task(4, startTime="2026-12-20T13:00:00Z"),  # Imposible: después del final
    ]
    fetch(connected)

    assert durations(connected) == {
        "Pieza 1": 120,
        "Pieza 2": 45,
        "Pieza 3": None,
        "Pieza 4": None,
    }
    # El total suma también los fallidos y los que están sin descontar.
    assert connected.get("/api/summary").json()["print_minutes"] == 165


def test_completa_la_duracion_de_los_trabajos_que_ya_estaban(connected, cloud):
    cloud.tasks = [task(1, startTime=None)]
    fetch(connected)
    connected.post("/api/printers/1/skip-pending")
    assert durations(connected) == {"Pieza 1": None}

    cloud.tasks = [task(1)]
    assert fetch(connected).json()["created"] == 0

    assert durations(connected) == {"Pieza 1": 120}
    # Lo demás no cambia.
    assert connected.get("/api/jobs").json()[0]["stock_status"] == "skipped"


def test_un_trabajo_eliminado_no_vuelve_de_la_nube(connected):
    fetch(connected)
    [job] = connected.get("/api/jobs").json()
    connected.delete(f"/api/jobs/{job['id']}", params={"return_grams": True})

    assert fetch(connected).json()["created"] == 0
    assert connected.get("/api/jobs").json() == []


def test_si_el_pase_caduca_hay_que_volver_a_conectar(connected, cloud):
    cloud.status = 401

    response = fetch(connected)

    assert response.status_code == 409
    assert "caducado" in response.json()["detail"]
    assert not is_connected(connected)


@pytest.mark.parametrize("status", [302, 403, 429, 500])
def test_un_fallo_de_la_nube_no_desconecta_ni_guarda_nada(connected, cloud, status):
    cloud.status = status

    assert fetch(connected).status_code == 409
    assert is_connected(connected)
    assert connected.get("/api/jobs").json() == []


def test_sin_conectar_no_se_pide_nada_a_la_nube(client, cloud):
    client.post(
        "/api/printers",
        json={"name": "Mi P2S", "model": "P2S", "acquired_on": "2026-01-15"},
    )

    assert "Conecta" in fetch(client).json()["detail"]
    assert cloud.requests == []


@pytest.mark.parametrize("status", [400, 401, 403])
def test_los_errores_no_muestran_datos_privados(client, cloud, credentials, status):
    cloud.status = status

    response = client.post("/api/bambu/login", json={"email": EMAIL, "code": "123456"})

    assert response.status_code == 409
    assert EMAIL not in response.text and "123456" not in response.text
    assert credentials.saved == {}


@pytest.mark.parametrize(
    ("color_hex", "name"),
    [
        ("#ffffff", "Blanco"),
        ("#161616", "Negro"),
        ("#c12e1f", "Rojo"),
        ("#0a2989", "Azul"),
        ("#a3d8e1", "Azul claro"),
        ("#3f8e43", "Verde"),
        ("#ff6a13", "Naranja"),
        ("#f7d959", "Amarillo"),
        ("#898989", "Gris"),
    ],
)
def test_nombre_de_los_colores(color_hex, name):
    assert color_name(color_hex) == name
