"""Lee trabajos de un archivo JSON. Hay uno de muestra en ejemplos/trabajos.json.

Solo entiende el formato: no conoce el stock ni la base de datos.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, ValidationError

from app.db.models import PrintResult
from app.domain.consumption import StockError

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Grams = Annotated[Decimal, Field(ge=0, le=100_000)]


class ImportedFilament(BaseModel):
    name: Text
    grams: Grams  # Todo lo gastado: pieza, purga y restos.
    color_hex: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")] | None = None


class ImportedJob(BaseModel):
    """Un trabajo tal como llega de fuera."""

    id: Text
    name: Text
    # AwareDatetime exige la zona horaria: sin ella, la hora sería ambigua.
    finished_at: AwareDatetime
    result: PrintResult
    filaments: Annotated[list[ImportedFilament], Field(min_length=1)]


class JobFile(BaseModel):
    jobs: list[ImportedJob]


class InvalidFileError(StockError):
    """El archivo no tiene el formato esperado."""


def read_jobs(content: str) -> list[ImportedJob]:
    """Convierte el texto del archivo en trabajos o explica qué dato está mal."""
    try:
        return JobFile.model_validate_json(content).jobs
    except ValidationError as error:
        # loc es la ruta hasta el dato, por ejemplo ("jobs", 0, "name").
        place = " > ".join(str(part) for part in error.errors()[0]["loc"])
        detail = f" Revisa el dato «{place}»." if place else ""
        raise InvalidFileError(
            f"El archivo no tiene el formato esperado.{detail}"
        ) from error
