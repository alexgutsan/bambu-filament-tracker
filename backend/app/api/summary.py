"""Rutas del resumen: cuánto queda, en qué se ha gastado y qué colores se usan más."""

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.dependencies import SessionDep
from app.db import ledger
from app.db.models import JobUsage, PrintJob, Spool, StockStatus
from app.domain.consumption import Consumption

router = APIRouter(prefix="/api/summary", tags=["Resumen"])


class Summary(BaseModel):
    spool_count: int
    remaining_grams: Decimal
    initial_grams: Decimal  # Lo que tenían esas bobinas al empezar.
    job_count: int
    print_grams: Decimal
    purge_grams: Decimal
    waste_grams: Decimal
    total_grams: Decimal


class ColorUse(BaseModel):
    """Un puesto del ranking de colores."""

    material: str
    color_name: str
    color_hex: str
    job_count: int
    total_grams: Decimal


@router.get("")
def get_summary(session: SessionDep) -> Summary:
    spool_count, remaining, initial = session.execute(
        select(
            func.count(Spool.id),
            func.sum(Spool.remaining_grams),
            func.sum(Spool.initial_grams),
        ).where(Spool.deleted_at.is_(None), Spool.is_archived.is_(False))
    ).one()

    # Solo cuentan los trabajos descontados. Incluye los eliminados sin devolver
    # sus gramos: ya no se ven en la lista, pero ese filamento se gastó.
    applied = PrintJob.stock_status == StockStatus.APPLIED
    job_count = session.scalar(select(func.count(PrintJob.id)).where(applied))
    sums = session.execute(
        select(
            func.sum(JobUsage.print_grams),
            func.sum(JobUsage.purge_grams),
            func.sum(JobUsage.waste_grams),
        )
        .join(PrintJob)
        .where(applied)
    ).one()
    # Sin filas, SUM devuelve None: lo tratamos como 0.
    used = Consumption(*(value or Decimal(0) for value in sums))

    return Summary(
        spool_count=spool_count,
        remaining_grams=remaining or Decimal(0),
        initial_grams=initial or Decimal(0),
        job_count=job_count,
        print_grams=used.print_grams,
        purge_grams=used.purge_grams,
        waste_grams=used.waste_grams,
        total_grams=used.total,
    )


@router.get("/colors")
def rank_colors(session: SessionDep) -> list[ColorUse]:
    """Colores usados, de más a menos trabajos. Si empatan, por gramos.

    Cuenta también las bobinas archivadas y eliminadas: aunque ya no estén,
    dicen qué colores se usan más.
    """
    uses = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, uses.c.job_id, uses.c.delta_grams)
        .join(uses, uses.c.spool_id == Spool.id)
        .order_by(Spool.id)
    ).all()

    # Varias bobinas de «PLA Negro» son el mismo color, aunque una se escribiera
    # «pla negro».
    groups: dict[tuple[str, str], list] = {}
    for row in rows:
        key = (row.Spool.material.casefold(), row.Spool.color_name.casefold())
        groups.setdefault(key, []).append(row)

    ranking = []
    for group in groups.values():
        newest = group[-1].Spool  # Da el nombre y el tono que se muestran.
        ranking.append(
            ColorUse(
                material=newest.material,
                color_name=newest.color_name,
                color_hex=newest.color_hex,
                # Un conjunto no repite: si un trabajo gastó dos bobinas del
                # mismo color, cuenta una sola vez.
                job_count=len({row.job_id for row in group}),
                total_grams=-sum(row.delta_grams for row in group),
            )
        )
    return sorted(ranking, key=lambda c: (c.job_count, c.total_grams), reverse=True)
