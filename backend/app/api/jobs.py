"""Rutas de los trabajos: importar, descontar, ajustar y revertir."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.dependencies import Grams, SessionDep, Text
from app.connectors.json_file import read_jobs
from app.db import ledger
from app.db.models import LedgerEntry, PrintJob, PrintResult, Spool, StockStatus
from app.domain.consumption import Consumption

router = APIRouter(prefix="/api", tags=["Trabajos"])


class UsageRead(BaseModel):
    """Consumo de un filamento."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filament: str
    print_grams: Decimal
    purge_grams: Decimal
    waste_grams: Decimal


class TakenRead(BaseModel):
    """Gramos que el trabajo tiene descontados ahora mismo de una bobina."""

    spool_name: str
    grams: Decimal


class JobRead(BaseModel):
    id: int
    name: str
    finished_at: datetime
    result: PrintResult
    stock_status: StockStatus
    total_grams: Decimal
    usages: list[UsageRead]
    taken: list[TakenRead]


class ImportRequest(BaseModel):
    # El texto del archivo, de unos 5 MB como máximo.
    content: Annotated[str, Field(max_length=5_000_000)]


class ImportResult(BaseModel):
    created: int
    already_imported: int


class ApplyRequest(BaseModel):
    # {id_consumo: [id_bobina, ...]}, en el orden en que se usaron.
    spools_by_usage: dict[int, list[int]]


class RevertRequest(BaseModel):
    reason: Text


class AdjustRequest(BaseModel):
    print_grams: Grams
    purge_grams: Grams
    waste_grams: Grams
    reason: Text


@router.get("/jobs", response_model=list[JobRead])
def list_jobs(session: SessionDep):
    """Trabajos importados, los más recientes primero."""
    jobs = session.scalars(
        select(PrintJob)
        .where(PrintJob.deleted_at.is_(None))
        .options(selectinload(PrintJob.usages))  # Trae los consumos de una vez.
        .order_by(PrintJob.finished_at.desc(), PrintJob.id.desc())
    ).all()

    # Suma los movimientos de cada trabajo en cada bobina.
    taken: dict[int, list[TakenRead]] = {}
    totals = session.execute(
        select(
            LedgerEntry.job_id,
            Spool,
            func.sum(LedgerEntry.delta_grams),
        )
        # Incluye las bobinas eliminadas, para que se siga viendo su nombre.
        .join(Spool, LedgerEntry.spool_id == Spool.id)
        .where(LedgerEntry.job_id.is_not(None))
        .group_by(LedgerEntry.job_id, Spool.id)
        .order_by(func.min(LedgerEntry.id))
    )
    for job_id, spool, total in totals:
        if total != 0:  # Los trabajos revertidos suman 0.
            name = f"{spool.material} {spool.color_name} de {spool.brand}"
            taken.setdefault(job_id, []).append(
                TakenRead(spool_name=name, grams=-total)
            )

    return [
        JobRead(
            id=job.id,
            name=job.name,
            finished_at=job.finished_at,
            result=job.result,
            stock_status=job.stock_status,
            total_grams=sum(ledger.consumption_of(u).total for u in job.usages),
            usages=[UsageRead.model_validate(usage) for usage in job.usages],
            taken=taken.get(job.id, []),
        )
        for job in jobs
    ]


@router.post("/printers/{printer_id}/import", response_model=ImportResult)
def import_jobs(printer_id: int, data: ImportRequest, session: SessionDep):
    """Guarda los trabajos nuevos de un archivo. No descuenta nada todavía.

    Si un trabajo del archivo está mal, no se guarda ninguno.
    """
    created = 0
    jobs = read_jobs(data.content)
    for job in jobs:
        _, is_new = ledger.register_job(
            session,
            printer_id=printer_id,
            external_job_id=job.id,
            name=job.name,
            finished_at=job.finished_at,
            result=job.result,
            consumptions=[
                (f.name, Consumption(f.print_grams, f.purge_grams, f.waste_grams))
                for f in job.filaments
            ],
        )
        created += is_new  # True cuenta como 1 y False como 0.
    return ImportResult(created=created, already_imported=len(jobs) - created)


# 204 significa «hecho, sin nada que devolver»: la interfaz vuelve a pedir la lista.
@router.post("/jobs/{job_id}/apply", status_code=204)
def apply_job(job_id: int, data: ApplyRequest, session: SessionDep) -> None:
    ledger.apply_job(session, job_id, data.spools_by_usage)


@router.post("/jobs/{job_id}/revert", status_code=204)
def revert_job(job_id: int, data: RevertRequest, session: SessionDep) -> None:
    ledger.revert_job(session, job_id, data.reason)


@router.delete("/jobs/{job_id}", status_code=204)
def delete_job(job_id: int, return_grams: bool, session: SessionDep) -> None:
    ledger.delete_job(session, job_id, return_grams)


@router.post("/usages/{usage_id}/adjustments", status_code=204)
def adjust_usage(usage_id: int, data: AdjustRequest, session: SessionDep) -> None:
    corrected = Consumption(data.print_grams, data.purge_grams, data.waste_grams)
    ledger.adjust_usage(session, usage_id, corrected, data.reason)
