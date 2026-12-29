"""Rutas de las bobinas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.api.dependencies import Grams, SessionDep, Text
from app.db import ledger
from app.db.models import LedgerEntry, LedgerType, Spool
from app.domain.consumption import NotFoundError

router = APIRouter(prefix="/api/spools", tags=["Bobinas"])


class SpoolDetails(BaseModel):
    """Datos que se pueden editar. Los gramos no: se corrigen con un movimiento."""

    material: Text
    color_name: Text
    color_hex: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
    brand: Text
    store: Text | None = None
    purchase_date: date | None = None
    price: Annotated[Decimal, Field(ge=0, le=100_000, decimal_places=2)] | None = None


class SpoolCreate(SpoolDetails):
    initial_grams: Annotated[Grams, Field(gt=0)]


class SpoolRead(SpoolDetails):
    model_config = ConfigDict(from_attributes=True)

    id: int
    initial_grams: Decimal
    remaining_grams: Decimal
    is_archived: bool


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
    if spool is None:
        raise NotFoundError("Esta bobina no existe.")
    return spool


@router.get("", response_model=list[SpoolRead])
def list_spools(session: SessionDep):
    """Todas las bobinas, también las archivadas; las más nuevas primero."""
    return session.scalars(select(Spool).order_by(Spool.id.desc())).all()


@router.post("", response_model=SpoolRead, status_code=201)
def create_spool(data: SpoolCreate, session: SessionDep):
    return ledger.create_spool(session, **data.model_dump())


@router.put("/{spool_id}", response_model=SpoolRead)
def update_spool(spool_id: int, data: SpoolDetails, session: SessionDep):
    spool = find_spool(session, spool_id)
    for field, value in data.model_dump().items():
        setattr(spool, field, value)
    return spool


@router.put("/{spool_id}/archived", response_model=SpoolRead)
def change_archived(spool_id: int, data: ArchiveChange, session: SessionDep):
    """Archiva o recupera una bobina. No se borra para conservar su historial."""
    spool = find_spool(session, spool_id)
    spool.is_archived = data.is_archived
    return spool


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
