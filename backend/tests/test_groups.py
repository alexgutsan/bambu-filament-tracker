"""Tests de los grupos de trabajos."""

from datetime import UTC, datetime, timedelta

import pytest

from app.connectors import bambu_cloud
from app.connectors.bambu_cloud import ImportedJob
from app.db.models import PrintResult
from app.domain.consumption import Consumption

URL = "/api/job-groups"
END = datetime(2026, 12, 1, 12, tzinfo=UTC)


@pytest.fixture
def lamp(client, monkeypatch):
    """Tres trabajos: base (100 g, 2 h), pantalla fallida (50 g, 1 h) y un pie
    del que no se sabe la duración (25 g)."""
    jobs = [
        ImportedJob(
            id=name,
            name=name,
            started_at=END - timedelta(hours=hours) if hours else None,
            finished_at=END,
            result=result,
            consumptions=[Consumption("PLA Negro", grams)],
        )
        for name, grams, hours, result in [
            ("Base", 100, 2, PrintResult.SUCCESS),
            ("Pantalla", 50, 1, PrintResult.FAILED),
            ("Pie", 25, None, PrintResult.SUCCESS),
        ]
    ]
    monkeypatch.setattr(bambu_cloud, "download_jobs", lambda: (jobs, 0))
    client.post(
        "/api/printers",
        json={"name": "Mi P2S", "model": "P2S", "acquired_on": "2026-01-15"},
    )
    client.post("/api/printers/1/import")
    return client


def job_ids(client, *names: str) -> list[int]:
    ids = {job["name"]: job["id"] for job in client.get("/api/jobs").json()}
    return [ids[name] for name in names]


def group_of(client) -> dict[str, int | None]:
    return {job["name"]: job["group_id"] for job in client.get("/api/jobs").json()}


def create(client, *names: str, name: str = "Lámpara"):
    body = {"name": name, "job_ids": job_ids(client, *names)}
    return client.post(URL, json=body)


def test_un_grupo_suma_sus_trabajos_y_no_toca_el_stock(lamp):
    spool = {
        "material": "PLA",
        "color_name": "Negro",
        "color_hex": "#1a1a1a",
        "brand": "Bambu Lab",
        "initial_grams": 1000,
        "price": 20,
    }
    lamp.post("/api/spools", json=spool)
    jobs_before = lamp.get("/api/jobs").json()
    summary = lamp.get("/api/summary").json()

    assert create(lamp, "Base", "Pantalla").status_code == 204

    assert lamp.get(URL).json() == [
        {
            "id": 1,
            "name": "Lámpara",
            "total_grams": "150.00",
            "cost": "3.00",
            "print_minutes": 180,
        }
    ]
    assert group_of(lamp) == {"Base": 1, "Pantalla": 1, "Pie": None}
    assert lamp.get("/api/spools").json()[0]["remaining_grams"] == "1000.00"
    assert lamp.get("/api/summary").json() == summary
    # Lo único que cambia en los trabajos es su grupo.
    after = lamp.get("/api/jobs").json()
    assert [job | {"group_id": None} for job in after] == jobs_before


def test_sin_precios_ni_duracion_no_se_inventan(lamp):
    create(lamp, "Pie", "Base")
    group = lamp.get(URL).json()[0]
    assert (group["cost"], group["print_minutes"]) == (None, 120)


def test_editar_y_deshacer_un_grupo(lamp):
    create(lamp, "Base", "Pantalla")
    data = {"name": "Lámpara azul", "job_ids": job_ids(lamp, "Pantalla", "Pie")}

    assert lamp.put(f"{URL}/1", json=data).status_code == 204
    group = lamp.get(URL).json()[0]
    assert (group["name"], group["total_grams"]) == ("Lámpara azul", "75.00")
    assert group_of(lamp) == {"Base": None, "Pantalla": 1, "Pie": 1}

    assert lamp.delete(f"{URL}/1").status_code == 204
    assert lamp.get(URL).json() == []
    assert set(group_of(lamp).values()) == {None}
    assert lamp.delete(f"{URL}/1").status_code == 404


def test_eliminar_trabajos_de_un_grupo(lamp):
    create(lamp, "Base", "Pantalla")
    base, screen = job_ids(lamp, "Base", "Pantalla")

    lamp.delete(f"/api/jobs/{base}?return_grams=true")
    assert lamp.get(URL).json()[0]["total_grams"] == "50.00"
    lamp.delete(f"/api/jobs/{screen}?return_grams=true")
    assert lamp.get(URL).json() == []


def test_rechaza_grupos_no_validos(lamp):
    create(lamp, "Base", "Pantalla")
    pie, base = job_ids(lamp, "Pie", "Base")

    assert create(lamp, "Pie").status_code == 409  # Hacen falta dos.
    repeated = create(lamp, "Pie", "Base")
    assert repeated.json()["detail"] == "«Base» ya está en otro grupo."
    missing = {"name": "X", "job_ids": [pie, 99]}
    assert lamp.post(URL, json=missing).status_code == 404
    # Si falla una edición, el grupo se queda como estaba.
    assert lamp.put(f"{URL}/1", json=missing).status_code == 404
    assert group_of(lamp) == {"Base": 1, "Pantalla": 1, "Pie": None}
    assert len(lamp.get(URL).json()) == 1


def test_un_trabajo_repetido_suma_todas_sus_veces(lamp):
    create(lamp, "Base", "Pantalla")
    [base] = job_ids(lamp, "Base")
    lamp.put(f"/api/jobs/{base}/times", json={"times": 3})

    group = lamp.get(URL).json()[0]
    # 3 x 100 g + 50 g, y 3 x 2 h + 1 h.
    assert (group["total_grams"], group["print_minutes"]) == ("350.00", 420)
    assert lamp.get("/api/summary").json()["print_minutes"] == 420
