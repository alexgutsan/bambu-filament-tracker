"""Tests de las revisiones de la impresora."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import update

from app.connectors import bambu_cloud
from app.connectors.bambu_cloud import ImportedJob
from app.db.models import Printer, PrintResult
from app.domain.consumption import Consumption
from app.domain.maintenance import TASKS, Usage, check

XY, Z = TASKS[0], TASKS[1]
FILTER = next(task for task in TASKS if task.id == "filtro")
CUTTER = next(task for task in TASKS if task.id == "cortador")
URL = "/api/printers/1/maintenance"


@pytest.mark.parametrize(
    ("task", "hours_per_day", "days"),
    [(XY, 5, 30), (XY, 4.9, 60), (XY, 0.9, 90), (Z, 5, 90), (Z, 1, 120), (Z, 0, 150)],
)
def test_el_plazo_depende_de_cuanto_se_imprime(task, hours_per_day, days):
    assert check(task, Usage(days, 0, 0), hours_per_day) == (1, "Toca hoy")
    assert check(task, Usage(days - 1, 0, 0), hours_per_day)[1] == "Queda 1 día"
    assert check(task, Usage(days + 3, 0, 0), hours_per_day)[1] == "Tocaba hace 3 días"


def test_filtro_por_horas_y_cortador_por_filamento():
    used = Usage(days=900, hours=1430.5, grams=6500)
    assert check(FILTER, used, 2)[1] == "Quedan 10 horas de impresión"
    assert check(CUTTER, used, 2)[1] == "Quedan 2 bobinas"
    assert check(FILTER, Usage(1, 1440, 0), 2) == (1, "Toca ya")


def new_printer(days_ago: int) -> dict:
    first_day = date.today() - timedelta(days=days_ago)
    return {"name": "Mi P2S", "model": "P2S", "acquired_on": first_day.isoformat()}


@pytest.fixture
def printing(client, monkeypatch):
    """Una impresora que lleva 59 días imprimiendo 2 horas diarias."""
    now = datetime.now(UTC)
    jobs = [
        ImportedJob(
            id=f"nube-{days}",
            name="Pieza",
            started_at=now - timedelta(days=days, hours=2),
            finished_at=now - timedelta(days=days),
            result=PrintResult.SUCCESS,
            consumptions=[Consumption("PLA Negro", 50)],
        )
        for days in range(60)
    ]
    monkeypatch.setattr(bambu_cloud, "download_jobs", lambda: (jobs, 0))
    client.post("/api/printers", json=new_printer(days_ago=59))
    client.post("/api/printers/1/import")
    return client


def tasks(client) -> dict[str, dict]:
    return {task["id"]: task for task in client.get(URL).json()["tasks"]}


def test_sin_fecha_de_estreno_se_cuenta_desde_el_primer_trabajo(printing):
    # Así están las impresoras guardadas antes de pedir este dato.
    with printing.app.state.engine.begin() as connection:
        connection.execute(update(Printer).values(acquired_on=None))
    assert printing.get(URL).json()["hours_per_day"] == pytest.approx(2, abs=0.1)
    found = tasks(printing)

    xy = found["ejes-xy"]
    assert (xy["status"], xy["remaining"]) == ("soon", "Queda 1 día")
    assert xy["history"] == []
    assert found["boquilla"]["status"] == "due"
    assert found["filtro"]["status"] == "ok"
    # Primero, lo más urgente.
    order = [task["progress"] for task in printing.get(URL).json()["tasks"]]
    assert order == sorted(order, reverse=True)


def test_sin_revisiones_se_cuenta_desde_el_estreno(printing):
    printer = new_printer(days_ago=100)
    assert printing.put("/api/printers/1", json=printer).status_code == 200

    data = printing.get(URL).json()
    assert data["counted_from"] == printer["acquired_on"]
    assert data["hours_per_day"] == pytest.approx(2, abs=0.1)  # No cambia.
    assert tasks(printing)["ejes-xy"]["remaining"] == "Tocaba hace 40 días"
    assert tasks(printing)["eje-z"]["remaining"] == "Quedan 20 días"

    # Es obligatoria y no puede ser futura.
    without_date = {"name": "Mi P2S", "model": "P2S"}
    assert printing.post("/api/printers", json=without_date).status_code == 422
    printer = new_printer(days_ago=-1)
    assert printing.put("/api/printers/1", json=printer).status_code == 409
    assert printing.post("/api/printers", json=printer).status_code == 409


def test_historial_de_una_revision(printing):
    today = date.today()
    before = today - timedelta(days=10)
    # Se apuntan desordenadas: cuenta la más reciente.
    for day in (today, before):
        answer = printing.post(f"{URL}/boquilla", json={"done_on": day.isoformat()})
        assert answer.status_code == 204
    nozzle = tasks(printing)["boquilla"]
    dates = [done["done_on"] for done in nozzle["history"]]
    assert dates == [today.isoformat(), before.isoformat()]
    assert nozzle["remaining"] == "Quedan 30 días"
    assert tasks(printing)["ejes-xy"]["status"] == "soon"  # Las demás no cambian.

    # Al borrar la última, manda la anterior. Sin ninguna, el estreno.
    newest, oldest = (done["id"] for done in nozzle["history"])
    assert printing.delete(f"{URL}/{newest}").status_code == 204
    assert tasks(printing)["boquilla"]["remaining"] == "Quedan 20 días"
    assert printing.delete(f"{URL}/{newest}").status_code == 404
    assert printing.delete(f"/api/printers/2/maintenance/{oldest}").status_code == 404
    printing.delete(f"{URL}/{oldest}")
    assert tasks(printing)["boquilla"]["status"] == "due"


def test_el_cortador_cuenta_el_filamento_desde_la_revision(printing):
    before = (date.today() - timedelta(days=10)).isoformat()
    printing.post(f"{URL}/cortador", json={"done_on": before})
    # Diez días a 50 g.
    assert tasks(printing)["cortador"]["progress"] == pytest.approx(500 / 8000)


def test_rechaza_revisiones_no_validas(printing):
    today = date.today()
    future = (today + timedelta(days=1)).isoformat()
    ok = {"done_on": today.isoformat()}
    assert printing.post(f"{URL}/filtro", json={"done_on": future}).status_code == 409
    assert printing.post(f"{URL}/otra", json=ok).status_code == 404
    assert printing.post(f"{URL}/filtro", json=ok).status_code == 204
    assert printing.post(f"{URL}/filtro", json=ok).status_code == 409  # Repetida.
    assert printing.get("/api/printers/9/maintenance").status_code == 404


def test_una_impresora_nueva_no_tiene_nada_pendiente(client):
    client.post("/api/printers", json=new_printer(days_ago=0))

    assert {task["status"] for task in tasks(client).values()} == {"ok"}
