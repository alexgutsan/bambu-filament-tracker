"""Punto de entrada del servidor de Bambu Tracker."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api import bambu, jobs, printers, spools, summary
from app.db.database import create_db_engine, database_path, upgrade_database
from app.domain.consumption import MissingGramsError, NotFoundError, StockError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Lo anterior a `yield` se ejecuta al arrancar; lo posterior, al cerrar."""
    path = database_path()
    upgrade_database(path)  # Crea las tablas la primera vez.
    engine = create_db_engine(path)
    app.state.engine = engine  # Las rutas lo usan para abrir sesiones.
    yield
    engine.dispose()


app = FastAPI(title="Bambu Tracker", lifespan=lifespan)
app.include_router(printers.router)
app.include_router(spools.router)
app.include_router(jobs.router)
app.include_router(summary.router)
app.include_router(bambu.router)


@app.exception_handler(StockError)
def show_stock_error(_request: Request, error: StockError) -> JSONResponse:
    """Convierte los errores de nuestras reglas en una respuesta con su mensaje."""
    status = 404 if isinstance(error, NotFoundError) else 409
    body: dict[str, str | int] = {"detail": str(error)}
    if isinstance(error, MissingGramsError):
        body["usage_id"] = error.usage_id
    return JSONResponse(body, status_code=status)


class Health(BaseModel):
    """Forma de la respuesta. FastAPI la valida y la convierte a JSON."""

    status: Literal["ok"]


# Todas las rutas empiezan por /api para distinguirlas de las páginas web.
@app.get("/api/health")
def get_health() -> Health:
    """Permite comprobar que el servidor está en marcha."""
    return Health(status="ok")
