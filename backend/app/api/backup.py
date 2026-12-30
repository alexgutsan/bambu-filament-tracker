"""Rutas para guardar y restaurar una copia de los datos."""

from datetime import date

from fastapi import APIRouter, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.db.backup import create_backup, restore_backup
from app.db.database import database_path
from app.domain.consumption import StockError
from app.language import t

router = APIRouter(prefix="/api/backup", tags=["Copia de seguridad"])

# Miles de trabajos ocupan unos pocos MB: esto es solo un freno.
MAX_BYTES = 100 * 1024 * 1024


class Restored(BaseModel):
    previous: str  # Archivo donde queda lo que había antes.


@router.get("")
def download_backup() -> Response:
    """Descarga una copia. No incluye el acceso a Bambu Lab, que está en Windows."""
    name = f"bambu-tracker-{date.today()}.db"
    return Response(
        create_backup(database_path()),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@router.post("")
async def upload_backup(request: Request) -> Restored:
    """Sustituye todos los datos por los de la copia que llega en la petición."""
    content = bytearray()
    async for piece in request.stream():
        content += piece
        if len(content) > MAX_BYTES:
            raise StockError(
                t(
                    "El archivo es demasiado grande para ser una copia.",
                    "The file is too large to be a backup.",
                )
            )
    # En otro hilo, para no parar el servidor mientras se restaura.
    previous = await run_in_threadpool(restore_backup, database_path(), bytes(content))
    return Restored(previous=previous)
