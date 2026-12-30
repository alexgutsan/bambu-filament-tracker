"""Rutas de los trabajos: importar, añadir, descontar, omitir, ajustar y revertir."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.dependencies import Grams, SessionDep, Text
from app.connectors import bambu_cloud
from app.db import ledger
from app.db.costs import cost_by_job, round_money
from app.db.models import LedgerEntry, PrintJob, PrintResult, Spool, StockStatus
from app.language import t

router = APIRouter(prefix="/api", tags=["Trabajos"])


class UsageRead(BaseModel):
    """Consumo de un filamento."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filament: str
    color_key: str  # El de las bobinas que coinciden, para proponerlas.
    color_hex: str | None
    grams: Decimal


class TakenRead(BaseModel):
    """Gramos que el trabajo tiene descontados ahora mismo de una bobina."""

    spool_name: str
    grams: Decimal


class JobRead(BaseModel):
    id: int
    name: str
    finished_at: datetime
    duration_minutes: int | None
    result: PrintResult
    stock_status: StockStatus
    group_id: int | None
    times: int  # Veces que se imprimió. Los demás datos ya suman todas.
    total_grams: Decimal
    # Coste aproximado del filamento; None si ninguna bobina tiene precio.
    cost: Decimal | None
    usages: list[UsageRead]
    taken: list[TakenRead]


class ImportResult(BaseModel):
    created: int
    already_imported: int
    # Los que Bambu Lab cuenta pero no se han traído: en curso o incompletos.
    left_out: int


class ManualUsage(BaseModel):
    spool_id: int
    grams: Annotated[Grams, Field(gt=0)]


class ManualJob(BaseModel):
    """Un trabajo escrito a mano, con las bobinas que gastó."""

    name: Text
    # AwareDatetime exige la zona horaria: sin ella, la hora sería ambigua.
    finished_at: AwareDatetime
    usages: Annotated[list[ManualUsage], Field(min_length=1, max_length=20)]


class ApplyRequest(BaseModel):
    # {id_consumo: [id_bobina, ...]}, en el orden en que se usaron.
    spools_by_usage: dict[int, list[int]]


class TimesRequest(BaseModel):
    times: Annotated[int, Field(ge=1, le=100)]


class RevertRequest(BaseModel):
    reason: Text


class AdjustRequest(BaseModel):
    grams: Grams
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
            name = f"{spool.material} {spool.color_name} {t('de', 'by')} {spool.brand}"
            taken.setdefault(job_id, []).append(
                TakenRead(spool_name=name, grams=-total)
            )

    costs = cost_by_job(session)
    return [
        JobRead(
            id=job.id,
            name=job.name,
            finished_at=job.finished_at,
            duration_minutes=job.duration_minutes,
            result=job.result,
            stock_status=job.stock_status,
            group_id=job.group_id,
            times=job.times,
            total_grams=sum(usage.grams for usage in job.usages),
            cost=None if (cost := costs.get(job.id)) is None else round_money(cost),
            usages=[UsageRead.model_validate(usage) for usage in job.usages],
            taken=taken.get(job.id, []),
        )
        for job in jobs
    ]


@router.post("/printers/{printer_id}/import")
def import_jobs(printer_id: int, session: SessionDep) -> ImportResult:
    """Guarda los trabajos nuevos del historial de Bambu Lab. No descuenta nada."""
    # La descarga va antes de usar la base de datos, para no bloquearla mientras.
    jobs, left_out = bambu_cloud.download_jobs()
    created = 0
    for job in jobs:
        _, is_new = ledger.register_job(
            session,
            printer_id=printer_id,
            external_job_id=job.id,
            name=job.name,
            started_at=job.started_at,
            finished_at=job.finished_at,
            result=job.result,
            consumptions=job.consumptions,
        )
        created += is_new  # True cuenta como 1 y False como 0.
    return ImportResult(
        created=created, already_imported=len(jobs) - created, left_out=left_out
    )


# 204 significa «hecho, sin nada que devolver»: la interfaz vuelve a pedir la lista.
@router.post("/printers/{printer_id}/jobs", status_code=204)
def add_manual_job(printer_id: int, data: ManualJob, session: SessionDep) -> None:
    """Añade un trabajo escrito a mano y lo descuenta de sus bobinas."""
    ledger.add_manual_job(
        session,
        printer_id=printer_id,
        name=data.name,
        finished_at=data.finished_at,
        grams_by_spool=[(usage.spool_id, usage.grams) for usage in data.usages],
    )


@router.post("/jobs/{job_id}/apply", status_code=204)
def apply_job(job_id: int, data: ApplyRequest, session: SessionDep) -> None:
    ledger.apply_job(session, job_id, data.spools_by_usage)


@router.put("/jobs/{job_id}/times", status_code=204)
def set_job_times(job_id: int, data: TimesRequest, session: SessionDep) -> None:
    """Indica cuántas veces se imprimió un trabajo."""
    ledger.set_job_times(session, job_id, data.times)


@router.post("/jobs/{job_id}/revert", status_code=204)
def revert_job(job_id: int, data: RevertRequest, session: SessionDep) -> None:
    ledger.revert_job(session, job_id, data.reason)


@router.post("/jobs/{job_id}/skip", status_code=204)
def skip_job(job_id: int, session: SessionDep) -> None:
    """Marca un trabajo como ya contado en los gramos de las bobinas."""
    ledger.skip_job(session, job_id)


@router.post("/printers/{printer_id}/skip-pending", status_code=204)
def skip_pending_jobs(printer_id: int, session: SessionDep) -> None:
    """Lo mismo con todos los trabajos sin descontar."""
    ledger.skip_pending_jobs(session, printer_id)


@router.delete("/jobs/{job_id}", status_code=204)
def delete_job(job_id: int, return_grams: bool, session: SessionDep) -> None:
    ledger.delete_job(session, job_id, return_grams)


@router.post("/usages/{usage_id}/adjustments", status_code=204)
def adjust_usage(usage_id: int, data: AdjustRequest, session: SessionDep) -> None:
    ledger.adjust_usage(session, usage_id, data.grams, data.reason)
