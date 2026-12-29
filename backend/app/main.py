"""Punto de entrada del servidor de Bambu Tracker."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from app.db.database import create_db_engine, database_path, upgrade_database


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Lo anterior a `yield` se ejecuta al arrancar; lo posterior, al cerrar."""
    engine = create_db_engine(database_path())
    upgrade_database(engine)  # Crea las tablas la primera vez.
    yield
    engine.dispose()


app = FastAPI(title="Bambu Tracker", lifespan=lifespan)


class Health(BaseModel):
    """Forma de la respuesta. FastAPI la valida y la convierte a JSON."""

    status: Literal["ok"]


# Todas las rutas empiezan por /api para distinguirlas de las páginas web.
@app.get("/api/health")
def get_health() -> Health:
    """Permite a la interfaz comprobar que el servidor está en marcha."""
    return Health(status="ok")
