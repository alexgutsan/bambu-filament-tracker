"""Tests de los trabajos, desde el archivo hasta el stock."""

from datetime import UTC, datetime

import pytest

from app.connectors import bambu_cloud
from app.connectors.bambu_cloud import ImportedJob
from app.db.models import PrintResult
from app.domain.consumption import Consumption

# Lo que entrega Bambu Lab en estos tests: (nombre, consumos), por orden de fecha.
EXAMPLE = [
    ("Maceta", [Consumption("PLA Negro", 105), Consumption("PLA Rojo", 57)]),
    ("Soporte de auriculares", [Consumption("PLA Negro", 39.65)]),
    ("Casco", [Consumption("PLA Negro", 882.5)]),
]


@pytest.fixture(autouse=True)
def history(monkeypatch):
    """Sustituye la descarga: ningún test sale a internet."""
    jobs = [
        ImportedJob(
            id=f"nube-{day}",
            name=name,
            started_at=None,
            finished_at=datetime(2026, 12, day, tzinfo=UTC),
            result=PrintResult.SUCCESS,
            consumptions=consumptions,
        )
        for day, (name, consumptions) in enumerate(EXAMPLE, 1)
    ]
    monkeypatch.setattr(bambu_cloud, "download_jobs", lambda: (jobs, 0))


def new_spool(client, color: str, grams: int = 1000) -> int:
    data = {
        "material": "PLA",
        "color_name": color,
        "color_hex": "#1a1a1a",
        "brand": "Bambu Lab",
        "initial_grams": grams,
    }
    return client.post("/api/spools", json=data).json()["id"]


def import_jobs(client):
    return client.post("/api/printers/1/import")


def remaining(client) -> dict[int, float]:
    spools = client.get("/api/spools").json()
    return {spool["id"]: float(spool["remaining_grams"]) for spool in spools}


def find_job(client, name: str) -> dict:
    return next(j for j in client.get("/api/jobs").json() if name in j["name"])


@pytest.fixture
def imported(client):
    """La impresora y los tres trabajos de ejemplo."""
    client.post(
        "/api/printers",
        json={"name": "Mi P2S", "model": "P2S", "acquired_on": "2026-01-15"},
    )
    response = import_jobs(client)
    assert response.json() == {"created": 3, "already_imported": 0, "left_out": 0}
    return client


def apply(client, job: dict, *spools: list[int]):
    ids = [usage["id"] for usage in job["usages"]]
    body = {"spools_by_usage": dict(zip(ids, spools, strict=True))}
    return client.post(f"/api/jobs/{job['id']}/apply", json=body)


def test_importar_dos_veces_no_duplica(imported):
    again = import_jobs(imported)

    assert again.json() == {"created": 0, "already_imported": 3, "left_out": 0}
    jobs = imported.get("/api/jobs").json()
    assert [job["stock_status"] for job in jobs] == ["pending"] * 3
    assert "Casco" in jobs[0]["name"]  # El más reciente va primero.


def test_descontar_ajustar_y_revertir(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    assert job["total_grams"] == "162.00"

    assert apply(client, job, [black], [red]).status_code == 204
    assert remaining(client) == {black: 895, red: 943}
    assert find_job(client, "Maceta")["taken"] == [
        {"spool_name": "PLA Negro de Bambu Lab", "grams": "105.00"},
        {"spool_name": "PLA Rojo de Bambu Lab", "grams": "57.00"},
    ]
    assert apply(client, job, [black], [red]).status_code == 409  # Ya descontado.

    correction = {"grams": 102.5}
    usage_url = f"/api/usages/{job['usages'][0]['id']}/adjustments"
    response = client.post(usage_url, json=correction | {"reason": "Pesado"})
    assert response.status_code == 204
    assert remaining(client) == {black: 897.5, red: 943}

    client.post(f"/api/jobs/{job['id']}/revert", json={"reason": "Era otro"})
    assert remaining(client) == {black: 1000, red: 1000}
    reverted = find_job(client, "Maceta")
    assert (reverted["stock_status"], reverted["taken"]) == ("reverted", [])


def test_si_la_bobina_se_acaba_se_anade_otra(imported):
    client = imported
    old, new = new_spool(client, "Negro", 40), new_spool(client, "Negro")
    job = find_job(client, "Casco")

    refused = apply(client, job, [old])
    assert refused.status_code == 409
    assert "Faltan 842,50 g" in refused.json()["detail"]
    # Indica el filamento, para que la interfaz pida otra bobina ahí.
    assert refused.json()["usage_id"] == job["usages"][0]["id"]
    assert remaining(client) == {old: 40, new: 1000}

    assert apply(client, job, [old, new]).status_code == 204
    assert remaining(client) == {old: 0, new: 157.5}


def test_importar_exige_una_impresora(client):
    response = import_jobs(client)

    assert response.status_code == 404


# --- Añadir a mano ---


def add_manual(client, *usages: tuple[int, float], **changes):
    body = {
        "name": "Llavero",
        "finished_at": "2026-12-28T10:00:00+01:00",
        "usages": [{"spool_id": id_, "grams": grams} for id_, grams in usages],
    }
    return client.post("/api/printers/1/jobs", json=body | changes)


def test_un_trabajo_a_mano_se_descuenta_en_el_momento(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")

    assert add_manual(client, (black, 12.5), (red, 3)).status_code == 204

    assert remaining(client) == {black: 987.5, red: 997}
    job = find_job(client, "Llavero")
    assert (job["stock_status"], job["total_grams"]) == ("applied", "15.50")
    assert [u["filament"] for u in job["usages"]] == ["PLA Negro", "PLA Rojo"]
    # Se puede repetir la misma pieza: es otro trabajo.
    assert add_manual(client, (black, 12.5)).status_code == 204
    assert remaining(client)[black] == 975
    # Y revertir, como cualquier otro.
    client.post(f"/api/jobs/{job['id']}/revert", json={"reason": "Error"})
    assert remaining(client) == {black: 987.5, red: 1000}


def test_un_trabajo_a_mano_que_falla_no_deja_nada_a_medias(imported):
    client = imported
    black, small = new_spool(client, "Negro"), new_spool(client, "Rojo", 10)

    refused = add_manual(client, (black, 50), (small, 11))

    assert refused.status_code == 409
    assert "Faltan 1,00 g" in refused.json()["detail"]
    assert remaining(client) == {black: 1000, small: 10}
    assert len(client.get("/api/jobs").json()) == 3
    assert add_manual(client, (999, 5)).status_code == 404


@pytest.mark.parametrize(
    "change",
    [
        {"name": " "},
        {"usages": []},
        {"usages": [{"spool_id": 1, "grams": 0}]},
        {"finished_at": "2026-12-28T10:00:00"},  # Sin zona horaria
    ],
)
def test_rechaza_trabajos_a_mano_mal_escritos(imported, change):
    black = new_spool(imported, "Negro")

    assert add_manual(imported, (black, 5), **change).status_code == 422
    assert remaining(imported) == {black: 1000}


# --- Eliminar ---


def delete_job(client, job: dict, return_grams: bool):
    params = {"return_grams": return_grams}
    return client.delete(f"/api/jobs/{job['id']}", params=params)


@pytest.mark.parametrize(("return_grams", "expected"), [(True, 1000), (False, 895)])
def test_eliminar_un_trabajo_descontado(imported, return_grams, expected):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    apply(client, job, [black], [red])

    assert delete_job(client, job, return_grams).status_code == 204

    assert len(client.get("/api/jobs").json()) == 2
    assert remaining(client)[black] == expected
    # Un trabajo eliminado ya no admite más cambios.
    assert apply(client, job, [black], [red]).status_code == 404
    usage_url = f"/api/usages/{job['usages'][0]['id']}/adjustments"
    grams = {"grams": 1}
    response = client.post(usage_url, json=grams | {"reason": "X"})
    assert response.status_code == 404


@pytest.mark.parametrize(("return_grams", "expected"), [(True, 1000), (False, 895)])
def test_un_trabajo_eliminado_no_vuelve(imported, return_grams, expected):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    apply(client, job, [black], [red])
    delete_job(client, job, return_grams)

    assert import_jobs(client).json()["created"] == 0

    assert len(client.get("/api/jobs").json()) == 2
    assert remaining(client)[black] == expected


def test_un_trabajo_sobrevive_a_la_bobina_que_uso(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    apply(client, job, [black], [red])

    client.delete(f"/api/spools/{black}")

    names = [t["spool_name"] for t in find_job(client, "Maceta")["taken"]]
    assert names == ["PLA Negro de Bambu Lab", "PLA Rojo de Bambu Lab"]
    # Revertir funciona, pero la bobina eliminada no reaparece.
    response = client.post(f"/api/jobs/{job['id']}/revert", json={"reason": "X"})
    assert response.status_code == 204
    assert remaining(client) == {red: 1000}
    # Tampoco se puede elegir para otro descuento.
    assert apply(client, job, [black], [red]).status_code == 404


# --- Resumen ---


def test_resumen_sin_datos(client):
    assert set(client.get("/api/summary").json().values()) == {0, "0", None}


def test_resumen_del_gasto(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    archived = new_spool(client, "Azul")
    client.put(f"/api/spools/{archived}/archived", json={"is_archived": True})
    pot, stand = find_job(client, "Maceta"), find_job(client, "auriculares")
    apply(client, pot, [black], [red])
    apply(client, stand, [black])
    expected = {
        "spool_count": 2,
        "remaining_grams": "1798.35",  # 2000 - 162 - 39.65
        "initial_grams": "2000.00",
        "job_count": 2,
        "total_grams": "201.65",
        "money_spent": None,  # Ninguna bobina tiene precio.
        "spools_price": None,
        "print_minutes": 0,  # Estos trabajos no tienen hora de inicio.
    }
    assert client.get("/api/summary").json() == expected

    # Limpiar la lista no cambia lo gastado...
    delete_job(client, pot, return_grams=False)
    assert client.get("/api/summary").json() == expected

    # ...pero devolver los gramos sí.
    delete_job(client, stand, return_grams=True)
    after = client.get("/api/summary").json()
    assert (after["job_count"], after["total_grams"]) == (1, "162.00")


def test_dinero_gastado(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo", 500)

    def set_price(spool_id: int, price: float) -> None:
        spool = next(s for s in client.get("/api/spools").json() if s["id"] == spool_id)
        client.put(f"/api/spools/{spool_id}", json=spool | {"price": price})

    def money() -> str:
        return client.get("/api/summary").json()["money_spent"]

    set_price(black, 20)  # 0,02 € por gramo
    set_price(red, 25)  # 0,05 € por gramo
    assert money() is None  # Aún no hay nada gastado.
    # Las archivadas suman en lo pagado por las bobinas; las eliminadas, no.
    client.put(f"/api/spools/{red}/archived", json={"is_archived": True})
    assert client.get("/api/summary").json()["spools_price"] == "45.00"
    client.put(f"/api/spools/{red}/archived", json={"is_archived": False})
    mistake = new_spool(client, "Azul")
    set_price(mistake, 99)
    client.delete(f"/api/spools/{mistake}")
    assert client.get("/api/summary").json()["spools_price"] == "45.00"

    apply(client, find_job(client, "Maceta"), [black], [red])
    assert money() == "4.95"  # 105 x 0,02 + 57 x 0,05

    # Sin bobina, se usa el precio medio: 45 € entre 1500 g, 0,03 € por gramo.
    client.post("/api/printers/1/skip-pending")
    assert money() == "32.61"  # 4,95 + (39,65 + 882,5) x 0,03


def test_coste_de_cada_trabajo(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo", 500)

    def cost(name: str) -> str | None:
        return find_job(client, name)["cost"]

    assert cost("Maceta") is None  # Ninguna bobina tiene precio.

    for spool_id, price in ((black, 20), (red, 25)):
        spool = next(s for s in client.get("/api/spools").json() if s["id"] == spool_id)
        client.put(f"/api/spools/{spool_id}", json=spool | {"price": price})
    # Sin descontar se estima con el precio medio: 0,03 € por gramo.
    assert cost("Maceta") == "4.86"  # 162 x 0,03
    assert cost("auriculares") == "1.19"  # 39,65 x 0,03

    # Al descontarlo se usa el precio de cada bobina, y al revertirlo, el medio.
    pot = find_job(client, "Maceta")
    apply(client, pot, [black], [red])
    assert cost("Maceta") == "4.95"  # 105 x 0,02 + 57 x 0,05
    client.post(f"/api/jobs/{pot['id']}/revert", json={"reason": "Prueba"})
    assert cost("Maceta") == "4.86"


# --- Uso de las bobinas y ranking de colores ---


def job_counts(client) -> dict[int, int]:
    return {s["id"]: s["job_count"] for s in client.get("/api/spools").json()}


def ranking(client) -> list[tuple]:
    colors = client.get("/api/summary/colors").json()
    return [(c["color_name"], c["job_count"], c["total_grams"]) for c in colors]


def test_cuenta_los_trabajos_de_cada_bobina(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    blue = new_spool(client, "Azul")
    assert ranking(client) == []

    pot, stand = find_job(client, "Maceta"), find_job(client, "auriculares")
    apply(client, pot, [black], [red])
    apply(client, stand, [black])

    assert job_counts(client) == {black: 2, red: 1, blue: 0}
    assert ranking(client) == [("Negro", 2, "144.65"), ("Rojo", 1, "57.00")]

    # Un ajuste no suma otro trabajo, y uno revertido deja de contar.
    grams = {"grams": 100}
    usage_url = f"/api/usages/{pot['usages'][0]['id']}/adjustments"
    client.post(usage_url, json=grams | {"reason": "Reparto"})
    assert job_counts(client)[black] == 2
    client.post(f"/api/jobs/{pot['id']}/revert", json={"reason": "Era otro"})
    assert job_counts(client) == {black: 1, red: 0, blue: 0}
    assert ranking(client) == [("Negro", 1, "39.65")]


def test_el_ranking_junta_las_bobinas_del_mismo_color(imported):
    client = imported
    old, new = new_spool(client, "Negro", 40), new_spool(client, "negro")
    apply(client, find_job(client, "Casco"), [old, new])

    # Las dos participaron en el trabajo, pero el color cuenta una sola vez.
    assert job_counts(client) == {old: 1, new: 1}
    assert ranking(client) == [("negro", 1, "882.50")]

    # Eliminar una bobina no cambia lo que se ha usado.
    client.delete(f"/api/spools/{old}")
    assert ranking(client) == [("negro", 1, "882.50")]


def test_los_trabajos_ya_contados_salen_en_las_estadisticas(imported):
    client = imported
    black = new_spool(client, "negro")
    apply(client, find_job(client, "auriculares"), [black])

    assert client.post("/api/printers/1/skip-pending").status_code == 204

    assert remaining(client) == {black: 960.35}
    after = client.get("/api/summary").json()
    assert (after["job_count"], after["total_grams"]) == (3, "1084.15")
    # Se juntan con la bobina del mismo material y color.
    assert ranking(client) == [("negro", 3, "1027.15"), ("Rojo", 1, "57.00")]

    # Uno eliminado deja de contar: sus gramos no salieron de ninguna bobina.
    delete_job(client, find_job(client, "Maceta"), return_grams=False)
    assert client.get("/api/summary").json()["total_grams"] == "922.15"


def test_marcar_un_solo_trabajo_como_ya_contado(imported):
    client = imported
    job = find_job(client, "Casco")

    assert client.post(f"/api/jobs/{job['id']}/skip").status_code == 204

    statuses = [j["stock_status"] for j in client.get("/api/jobs").json()]
    assert statuses == ["skipped", "pending", "pending"]


# --- Reposición ---


def restock(client) -> list[tuple]:
    colors = client.get("/api/summary/restock").json()
    return [(c["color_key"], float(c["remaining_grams"])) for c in colors]


def correct(client, spool_id: int, grams: float) -> None:
    body = {"actual_grams": grams, "reason": "Pesada"}
    client.post(f"/api/spools/{spool_id}/corrections", json=body)


def test_avisa_cuando_queda_un_cuarto_de_bobina(client):
    black = new_spool(client, "Negro")
    small = new_spool(client, "Rojo", 200)  # Pequeña, pero llena.

    correct(client, black, 250.01)
    assert restock(client) == []
    correct(client, black, 250)
    assert restock(client) == [("pla negro", 250)]
    correct(client, small, 50)
    assert restock(client) == [("pla rojo", 50), ("pla negro", 250)]

    # Con otra bobina del mismo color, ya no hace falta pedir.
    new_spool(client, "negro")
    assert restock(client) == [("pla rojo", 50)]


def test_un_color_archivado_esta_agotado_y_uno_eliminado_no_se_pide(client):
    black = new_spool(client, "Negro")
    client.put(f"/api/spools/{black}/archived", json={"is_archived": True})
    assert restock(client) == [("pla negro", 0)]

    client.delete(f"/api/spools/{black}")
    assert restock(client) == []


def test_primero_se_piden_los_colores_que_mas_se_usan(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    apply(client, find_job(client, "auriculares"), [black])
    correct(client, black, 200)
    correct(client, red, 10)

    assert restock(client) == [("pla negro", 200), ("pla rojo", 10)]


# --- Trabajos repetidos ---


def set_times(client, job: dict, times: int):
    return client.put(f"/api/jobs/{job['id']}/times", json={"times": times})


def test_repetir_un_trabajo_multiplica_sus_gramos(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    pot = find_job(client, "Maceta")
    assert pot["times"] == 1

    # Sin descontar no toca las bobinas. Al descontarlo, resta las tres veces.
    assert set_times(client, pot, 3).status_code == 204
    pot = find_job(client, "Maceta")
    assert (pot["times"], pot["total_grams"]) == (3, "486.00")
    assert remaining(client) == {black: 1000, red: 1000}
    apply(client, pot, [black], [red])
    assert remaining(client) == {black: 685, red: 829}

    # Ya descontado, se anota solo la diferencia.
    set_times(client, pot, 2)
    assert remaining(client) == {black: 790, red: 886}
    history = client.get(f"/api/spools/{black}/ledger").json()
    assert "Impreso 2x en total" in str(history)

    # Cuenta como dos trabajos en todas partes, y traer el historial no lo cambia.
    import_jobs(client)
    assert find_job(client, "Maceta")["times"] == 2
    assert client.get("/api/summary").json()["job_count"] == 2
    assert {c["job_count"] for c in client.get("/api/summary/colors").json()} == {2}
    assert {s["job_count"] for s in client.get("/api/spools").json()} == {2}

    # Al revertirlo vuelve todo.
    client.post(f"/api/jobs/{pot['id']}/revert", json={"reason": "Prueba"})
    assert remaining(client) == {black: 1000, red: 1000}


def test_repetir_sin_gramos_suficientes_no_cambia_nada(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo", 100)
    pot = find_job(client, "Maceta")
    apply(client, pot, [black], [red])

    # Del negro hay de sobra, pero del rojo faltan: se deshacen los dos.
    assert set_times(client, pot, 2).status_code == 409
    assert remaining(client) == {black: 895, red: 43}
    assert find_job(client, "Maceta") == pot | {
        "stock_status": "applied",
        "taken": find_job(client, "Maceta")["taken"],
    }


def test_repetir_un_trabajo_ya_contado_solo_cambia_las_estadisticas(imported):
    client = imported
    black = new_spool(client, "Negro")
    stand = find_job(client, "auriculares")
    client.post(f"/api/jobs/{stand['id']}/skip")

    set_times(client, stand, 2)
    assert remaining(client) == {black: 1000}
    summary = client.get("/api/summary").json()
    assert (summary["job_count"], summary["total_grams"]) == (2, "79.30")


def test_repeticiones_no_validas(imported):
    pot = find_job(imported, "Maceta")
    assert set_times(imported, pot, 0).status_code == 422
    assert set_times(imported, pot, 101).status_code == 422
    assert set_times(imported, {"id": 99}, 2).status_code == 404
