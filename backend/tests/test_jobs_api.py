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

    correction = {"print_grams": 100, "purge_grams": 0, "waste_grams": 2.5}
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
        ({"filaments": [{"name": "PLA", "print_grams": -1}]}, "print_grams"),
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
    grams = {"print_grams": 1, "purge_grams": 0, "waste_grams": 0}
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
