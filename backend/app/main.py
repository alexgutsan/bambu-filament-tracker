"""Punto de entrada del servidor de Bambu Tracker."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Bambu Tracker")


class Health(BaseModel):
    """Forma de la respuesta. FastAPI la valida y la convierte a JSON."""

    status: Literal["ok"]


# Todas las rutas empiezan por /api para distinguirlas de las páginas web.
@app.get("/api/health")
def get_health() -> Health:
    """Permite a la interfaz comprobar que el servidor está en marcha."""
    return Health(status="ok")
