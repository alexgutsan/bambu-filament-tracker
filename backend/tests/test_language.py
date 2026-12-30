"""Comprueba los dos idiomas: cuál se usa, dónde se guarda y los textos."""

import re
from pathlib import Path

import pytest

from app import language
from app.domain.colors import COLORS, color_key, color_name
from app.domain.maintenance import TASKS

FRONTEND = Path(__file__).parents[2] / "frontend/src"
SPOOL = {
    "material": "PLA",
    "color_name": "Blanco",
    "color_hex": "#ffffff",
    "brand": "Bambu Lab",
    "initial_grams": "1000",
}


@pytest.fixture
def english(monkeypatch):
    monkeypatch.setattr(language, "_current", "en")


@pytest.mark.parametrize("windows", ["es", "en"])
def test_al_principio_usa_el_idioma_de_windows(tmp_path, monkeypatch, windows):
    monkeypatch.setattr(language, "_windows_language", lambda: windows)
    language.load_language(tmp_path)
    assert language.current_language() == windows


def test_recuerda_el_idioma_elegido(client, tmp_path):
    assert client.get("/api/language").json() == {"language": "es"}
    assert client.put("/api/language", json={"language": "en"}).status_code == 204
    assert client.get("/api/language").json() == {"language": "en"}

    # Al volver a abrir el programa se lee del archivo, no de Windows (español).
    language._current = "es"
    language.load_language(tmp_path)
    assert language.current_language() == "en"


def test_rechaza_otros_idiomas_y_un_archivo_estropeado(client, tmp_path):
    assert client.put("/api/language", json={"language": "fr"}).status_code == 422
    (tmp_path / language.FILE).write_bytes(b"\xff\xfe")
    language.load_language(tmp_path)
    assert language.current_language() == "es"


def test_los_errores_salen_en_ingles(client, english):
    error = client.put("/api/spools/99", json=SPOOL)
    assert error.json()["detail"] == "This spool does not exist."


def test_las_revisiones_salen_en_ingles(client, english):
    printer = {"name": "P2S", "model": "P2S", "acquired_on": "2026-01-15"}
    printer_id = client.post("/api/printers", json=printer).json()["id"]
    tasks = client.get(f"/api/printers/{printer_id}/maintenance").json()["tasks"]
    assert {task["name"] for task in tasks} == {task.name[1] for task in TASKS}
    spanish = re.compile(r"[áéíóúñ¿¡]|\b(de|el|la|los|cada|hace|quedan)\b", re.I)
    for task in tasks:
        for text in [task["name"], task["every"], task["remaining"], *task["steps"]]:
            assert not spanish.search(text), text


@pytest.mark.parametrize("spanish, english_name, color_hex", COLORS)
def test_un_color_es_el_mismo_en_los_dos_idiomas(
    monkeypatch, spanish, english_name, color_hex
):
    assert color_name(color_hex) == spanish
    monkeypatch.setattr(language, "_current", "en")
    assert color_name(color_hex) == english_name
    assert color_key(f"PLA {english_name}") == color_key(f"pla {spanish}")


def test_no_confunde_colores_parecidos():
    assert color_key("PLA Light Blue") == color_key("PLA Azul claro")
    assert color_key("PLA Light Blue") != color_key("PLA Blue")
    assert color_key("PLA Grey") == color_key("PLA Gris")
    assert color_key("PLA Blue") != color_key("PETG Blue")
    assert color_key("PLA Skyblue") == "pla skyblue"  # No es un color conocido.


def test_un_trabajo_reconoce_su_bobina_en_otro_idioma(client):
    """La interfaz propone la bobina cuyo color_key es el del filamento."""
    client.post("/api/spools", json=SPOOL)
    spool = client.get("/api/spools").json()[0]
    assert spool["color_key"] == color_key("PLA White") == color_key("PLA Blanco")


def test_ningun_texto_de_la_interfaz_se_queda_sin_traducir():
    """Busca letras y signos españoles fuera de t("español", "inglés")."""
    text = r"\"(?:[^\"\\]|\\.)*\"|`[^`]*`"
    pair = re.compile(rf"\bt\(\s*(?:{text}),\s*(?:{text}),?\s*\)")
    comment = re.compile(r"/\*.*?\*/|(?<!:)//[^\n]*", re.S)
    for file in FRONTEND.rglob("*.ts*"):
        code = pair.sub("", comment.sub("", file.read_text("utf-8")))
        code = code.replace('"Español"', "")  # El selector de idioma.
        assert not re.search(r"[áéíóúñ¿¡«»]", code, re.I), file.name
