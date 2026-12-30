"""Idioma de los textos: español o inglés.

Cada texto se escribe con sus dos versiones juntas: t("Bobina", "Spool"). Al
principio se usa el idioma de Windows. El que elige el usuario se guarda en un
archivo junto a la base de datos: la ventana del programa no recuerda nada al
cerrarse.
"""

import ctypes
from pathlib import Path
from typing import Literal

Language = Literal["es", "en"]

# Un texto que se elige más tarde: (español, inglés). Se lee con t(*texto).
Text = tuple[str, str]

FILE = "language.txt"
SPANISH = 0x0A  # Número con el que Windows identifica el español de cualquier país.

# Hay un solo usuario, así que basta con un valor para todo el programa.
_current: Language = "es"


def t(spanish: str, english: str) -> str:
    """El texto en el idioma actual."""
    return english if _current == "en" else spanish


def current_language() -> Language:
    return _current


def load_language(folder: Path) -> None:
    """Usa el idioma que eligió el usuario o, si no ha elegido, el de Windows."""
    global _current
    file = folder / FILE
    # «replace»: un archivo estropeado no impide abrir el programa.
    saved = file.read_text("utf-8", "replace") if file.is_file() else ""
    saved = saved.strip()
    _current = saved if saved in ("es", "en") else _windows_language()


def save_language(folder: Path, language: Language) -> None:
    global _current
    (folder / FILE).write_text(language, "utf-8")
    _current = language


def _windows_language() -> Language:
    # Los diez primeros bits son el idioma; los demás, el país.
    code = ctypes.WinDLL("kernel32").GetUserDefaultUILanguage() & 0x3FF
    return "es" if code == SPANISH else "en"
