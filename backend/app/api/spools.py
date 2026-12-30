"""Rutas de las bobinas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select

from app.api.dependencies import Grams, SessionDep, Text
from app.db import ledger
from app.db.models import LedgerEntry, LedgerType, PrintJob, Spool
from app.domain.consumption import NotFoundError
from app.language import t

router = APIRouter(prefix="/api/spools", tags=["Bobinas"])


class SpoolDetails(BaseModel):
    """Datos de una bobina que escribe el usuario, al crearla o al editarla."""

    material: Text
    color_name: Text
    color_hex: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
    brand: Text
    store: Text | None = None
    purchase_date: date | None = None
    price: Annotated[Decimal, Field(ge=0, le=100_000, decimal_places=2)] | None = None
    initial_grams: Annotated[Grams, Field(gt=0)]


class SpoolRead(SpoolDetails):
    model_config = ConfigDict(from_attributes=True)

    id: int
    color_key: str  # Permite juntar las bobinas del mismo color.
    remaining_grams: Decimal
    is_archived: bool


class SpoolInList(SpoolRead):
    job_count: int  # En cuántos trabajos descontados ha participado.


class Correction(BaseModel):
    actual_grams: Grams
    reason: Text


class ArchiveChange(BaseModel):
    is_archived: bool


class LedgerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: LedgerType
    delta_grams: Decimal
    note: str
    created_at: datetime


def find_spool(session: SessionDep, spool_id: int) -> Spool:
    spool = session.get(Spool, spool_id)
    if spool is None or spool.deleted_at:
        raise NotFoundError(t("Esta bobina no existe.", "This spool does not exist."))
    return spool


@router.get("")
def list_spools(session: SessionDep) -> list[SpoolInList]:
    """Bobinas en uso y archivadas, las más nuevas primero."""
    uses = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, func.coalesce(func.sum(PrintJob.times), 0))
        # outerjoin conserva las bobinas sin trabajos, con un recuento de 0.
        .outerjoin(uses, uses.c.spool_id == Spool.id)
        .outerjoin(PrintJob, PrintJob.id == uses.c.job_id)
        .where(Spool.deleted_at.is_(None))
        .group_by(Spool.id)
        .order_by(Spool.id.desc())
    )
    return [
        SpoolInList(**SpoolRead.model_validate(spool).model_dump(), job_count=job_count)
        for spool, job_count in rows
    ]


@router.post("", response_model=SpoolRead, status_code=201)
def create_spool(data: SpoolDetails, session: SessionDep):
    return ledger.create_spool(session, **data.model_dump())


@router.put("/{spool_id}", response_model=SpoolRead)
def update_spool(spool_id: int, data: SpoolDetails, session: SessionDep):
    spool = find_spool(session, spool_id)
    # Los gramos cambian con un movimiento; el resto, directamente.
    ledger.change_initial_grams(session, spool, data.initial_grams)
    for field, value in data.model_dump(exclude={"initial_grams"}).items():
        setattr(spool, field, value)
    return spool


@router.put("/{spool_id}/archived", response_model=SpoolRead)
def change_archived(spool_id: int, data: ArchiveChange, session: SessionDep):
    """Archiva o recupera una bobina terminada."""
    spool = find_spool(session, spool_id)
    spool.is_archived = data.is_archived
    return spool


@router.delete("/{spool_id}", status_code=204)
def delete_spool(
    spool_id: int,
    session: SessionDep,
    reason: Annotated[str, Query(max_length=100)] = "",
) -> None:
    """Elimina una bobina, por ejemplo porque se ha tirado."""
    ledger.delete_spool(session, spool_id, reason)


@router.post("/{spool_id}/corrections", response_model=SpoolRead)
def correct_grams(spool_id: int, data: Correction, session: SessionDep):
    """Corrige lo que queda, por ejemplo después de pesar la bobina."""
    return ledger.correct_spool(session, spool_id, data.actual_grams, data.reason)


@router.get("/{spool_id}/ledger", response_model=list[LedgerRead])
def list_movements(spool_id: int, session: SessionDep):
    """Movimientos de una bobina, los más recientes primero."""
    find_spool(session, spool_id)
    return session.scalars(
        select(LedgerEntry)
        .where(LedgerEntry.spool_id == spool_id)
        .order_by(LedgerEntry.id.desc())
    ).all()
