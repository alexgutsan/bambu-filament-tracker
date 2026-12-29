"""Tests de los trabajos, desde el archivo hasta el stock."""

import json
from pathlib import Path

import pytest

EXAMPLE = Path(__file__).parents[2] / "ejemplos" / "trabajos.json"


def new_spool(client, color: str, grams: int = 1000) -> int:
    data = {
        "material": "PLA",
        "color_name": color,
        "color_hex": "#1a1a1a",
        "brand": "Bambu Lab",
        "initial_grams": grams,
    }
    return client.post("/api/spools", json=data).json()["id"]


def import_file(client, content: str):
    return client.post("/api/printers/1/import", json={"content": content})


def remaining(client) -> dict[int, float]:
    spools = client.get("/api/spools").json()
    return {spool["id"]: float(spool["remaining_grams"]) for spool in spools}


def find_job(client, name: str) -> dict:
    return next(j for j in client.get("/api/jobs").json() if name in j["name"])


@pytest.fixture
def imported(client):
    """La impresora y los trabajos del archivo de ejemplo."""
    client.post("/api/printers", json={"name": "Mi P2S", "model": "P2S"})
    response = import_file(client, EXAMPLE.read_text(encoding="utf-8"))
    assert response.json() == {"created": 3, "already_imported": 0}
    return client


def apply(client, job: dict, *spools: list[int]):
    ids = [usage["id"] for usage in job["usages"]]
    body = {"spools_by_usage": dict(zip(ids, spools, strict=True))}
    return client.post(f"/api/jobs/{job['id']}/apply", json=body)


def test_importar_dos_veces_no_duplica(imported):
    again = import_file(imported, EXAMPLE.read_text(encoding="utf-8"))

    assert again.json() == {"created": 0, "already_imported": 3}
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


@pytest.mark.parametrize(
    ("change", "place"),
    [
        ({"finished_at": "2026-12-26T18:30:00"}, "finished_at"),  # Sin zona horaria
        ({"result": "bien"}, "result"),
        ({"filaments": []}, "filaments"),
        ({"filaments": [{"name": "PLA", "grams": -1}]}, "grams"),
    ],
)
def test_un_trabajo_mal_escrito_anula_toda_la_importacion(client, change, place):
    client.post("/api/printers", json={"name": "Mi P2S", "model": "P2S"})
    content = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    content["jobs"][2] |= change

    response = import_file(client, json.dumps(content))

    assert response.status_code == 409
    assert place in response.json()["detail"]
    assert client.get("/api/jobs").json() == []


@pytest.mark.parametrize("content", ["", "hola", "[]", '{"otra": 1}'])
def test_rechaza_archivos_que_no_son_de_trabajos(client, content):
    client.post("/api/printers", json={"name": "Mi P2S", "model": "P2S"})

    response = import_file(client, content)

    assert response.status_code == 409
    assert "formato" in response.json()["detail"]


def test_importar_exige_una_impresora(client):
    response = import_file(client, EXAMPLE.read_text(encoding="utf-8"))

    assert response.status_code == 404


# --- Eliminar ---


def import_example(client) -> dict:
    return import_file(client, EXAMPLE.read_text(encoding="utf-8")).json()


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


def test_reimportar_un_trabajo_eliminado_lo_recupera_sin_descontar(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    apply(client, job, [black], [red])
    delete_job(client, job, return_grams=True)

    assert import_example(client) == {"created": 1, "already_imported": 2}

    again = find_job(client, "Maceta")
    assert (again["stock_status"], again["total_grams"]) == ("pending", "162.00")
    assert remaining(client) == {black: 1000, red: 1000}
    # Vuelve a funcionar como uno nuevo.
    assert apply(client, again, [black], [red]).status_code == 204
    assert remaining(client) == {black: 895, red: 943}


def test_reimportar_uno_eliminado_sin_devolver_no_descuenta_dos_veces(imported):
    client = imported
    black, red = new_spool(client, "Negro"), new_spool(client, "Rojo")
    job = find_job(client, "Maceta")
    apply(client, job, [black], [red])
    delete_job(client, job, return_grams=False)

    import_example(client)

    again = find_job(client, "Maceta")
    assert again["stock_status"] == "applied"
    assert apply(client, again, [black], [red]).status_code == 409
    assert remaining(client) == {black: 895, red: 943}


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
    assert set(client.get("/api/summary").json().values()) == {0, "0"}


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
    }
    assert client.get("/api/summary").json() == expected

    # Limpiar la lista no cambia lo gastado...
    delete_job(client, pot, return_grams=False)
    assert client.get("/api/summary").json() == expected

    # ...pero devolver los gramos sí.
    delete_job(client, stand, return_grams=True)
    after = client.get("/api/summary").json()
    assert (after["job_count"], after["total_grams"]) == (1, "162.00")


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
