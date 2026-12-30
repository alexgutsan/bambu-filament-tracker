"""Tests del aviso de datos personales al generar el programa."""

from pathlib import Path

import build_program


def test_encuentra_datos_personales(tmp_path):
    folder = tmp_path / "Bambu Tracker"
    (folder / "_internal").mkdir(parents=True)
    (folder / "_internal" / "limpio.txt").write_text("nada que ver")
    assert build_program.find_private_data(folder) == []

    # El pase se escribe en trozos para que no parezca uno de verdad.
    token = ".".join(["eyJ" + "a" * 20, "b" * 20, "c" * 20])
    (folder / "inventario.db").write_text("")
    (folder / "pase.txt").write_text(f"x{token}")
    (folder / "ruta.txt").write_text(f"{Path.home()}\\proyecto")

    found = build_program.find_private_data(folder)
    assert sorted(found) == ["inventario.db", "pase.txt", "ruta.txt"]


def test_busca_todos_los_correos_de_git(tmp_path, monkeypatch):
    """No basta con el del proyecto, que puede ser el anónimo de GitHub."""
    config = tmp_path / "gitconfig"
    config.write_text("[user]\nemail = real@example.com\nemail = anonimo@example.com\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    folder = tmp_path / "Bambu Tracker"
    folder.mkdir()
    (folder / "real.txt").write_text("autor: Real@example.com")
    (folder / "anonimo.txt").write_text("autor: anonimo@example.com")

    found = build_program.find_private_data(folder)
    assert sorted(found) == ["anonimo.txt", "real.txt"]
