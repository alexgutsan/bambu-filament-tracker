"""Punto de entrada del servidor de Bambu Tracker."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.api import (
    backup,
    bambu,
    groups,
    jobs,
    language,
    maintenance,
    printers,
    spools,
    summary,
)
from app.db.backup import open_database
from app.db.database import create_db_engine, database_path
from app.domain.consumption import MissingGramsError, NotFoundError, StockError
from app.frontend import serve_frontend
from app.language import load_language, t


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Lo anterior a `yield` se ejecuta al arrancar; lo posterior, al cerrar."""
    path = database_path()
    load_language(path.parent)
    open_database(path)  # Crea las tablas la primera vez.
    engine = create_db_engine(path)
    app.state.engine = engine  # Las rutas lo usan para abrir sesiones.
    yield
    engine.dispose()


app = FastAPI(title="Bambu Tracker", lifespan=lifespan)
# Solo se atiende a quien llama a este ordenador por su nombre. Impide que otra
# web se haga pasar por local para leer tus datos.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def reject_other_websites(request: Request, call_next):
    """Rechaza los cambios que pida otra página abierta en tu navegador.

    El navegador añade esta cabecera a cada petición y las páginas no pueden
    falsificarla. Las consultas no hace falta frenarlas: no cambian nada y el
    navegador no deja que otra web lea la respuesta.
    """
    # «same-site» sería otro programa de este ordenador, en otro puerto. Sin
    # cabecera no hay navegador, y «none» es una dirección escrita a mano.
    origin = request.headers.get("sec-fetch-site", "none")
    if origin not in ("same-origin", "none") and request.method != "GET":
        return JSONResponse(
            {"detail": t("Petición de otra web.", "Request from another website.")},
            status_code=403,
        )
    return await call_next(request)


app.include_router(printers.router)
app.include_router(spools.router)
app.include_router(jobs.router)
app.include_router(groups.router)
app.include_router(summary.router)
app.include_router(bambu.router)
app.include_router(maintenance.router)
app.include_router(backup.router)
app.include_router(language.router)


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


serve_frontend(app)  # La última: recibe todo lo que no es de /api.
