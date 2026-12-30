"""Sirve la interfaz ya compilada, para que baste con un solo programa.

Mientras se desarrolla no se usa: la sirve Vite en el puerto 3000.
"""

import mimetypes
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

# Lo que genera «npm run build». En el programa empaquetado va junto a Python;
# _MEIPASS es la carpeta donde PyInstaller deja sus archivos.
FRONTEND_FOLDER = (
    Path(sys._MEIPASS) / "frontend"
    if getattr(sys, "frozen", False)
    else Path(__file__).parents[2] / "frontend" / "dist"
)

# Windows permite que otros programas cambien el tipo de los .js, y entonces el
# navegador se niega a ejecutarlos. Aquí se fija el correcto.
mimetypes.add_type("text/javascript", ".js")

HEADERS = {
    # El navegador pregunta siempre si hay algo nuevo: tras actualizar el
    # programa no se queda con la interfaz antigua.
    "Cache-Control": "no-cache",
    # Solo se cargan archivos de la propia aplicación, y ninguna otra web puede
    # mostrarla dentro de la suya para engañarte y que pulses un botón.
    "Content-Security-Policy": (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
}


class FrontendFiles(StaticFiles):
    """Archivos de la interfaz, con las cabeceras de arriba."""

    async def get_response(self, path: str, scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers.update(HEADERS)
        return response


def serve_frontend(app: FastAPI, folder: Path = FRONTEND_FOLDER) -> None:
    """Añade la interfaz, si está compilada.

    Va después de las rutas de /api: solo recibe lo que ellas no atienden.
    """
    if folder.is_dir():
        app.mount("/", FrontendFiles(directory=folder, html=True))
