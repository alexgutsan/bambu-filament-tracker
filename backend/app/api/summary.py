"""Rutas del resumen: lo que queda, el gasto, el ranking y qué reponer."""

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, or_, select

from app.api.dependencies import SessionDep
from app.db import ledger
from app.db.models import JobUsage, PrintJob, Spool, StockStatus

router = APIRouter(prefix="/api/summary", tags=["Resumen"])

# Conviene reponer un color cuando queda esta parte de una bobina, o menos.
RESTOCK_SHARE = Decimal("0.25")

# Gris para los filamentos de los que no se sabe el color.
UNKNOWN_COLOR = "#8b9196"


class Summary(BaseModel):
    spool_count: int
    remaining_grams: Decimal
    initial_grams: Decimal  # Lo que tenían esas bobinas al empezar.
    job_count: int
    total_grams: Decimal


class ColorUse(BaseModel):
    """Un puesto del ranking de colores."""

    color_key: str
    material: str
    color_name: str
    color_hex: str
    job_count: int
    total_grams: Decimal


class ColorToRestock(BaseModel):
    """Un color que conviene pedir."""

    color_key: str
    material: str
    color_name: str
    color_hex: str
    remaining_grams: Decimal
    job_count: int


def spent() -> ColumnElement[bool]:
    """Condición de los trabajos que han gastado filamento.

    Los descontados cuentan aunque se eliminen sin devolver sus gramos: ya no se
    ven en la lista, pero ese filamento se gastó.
    """
    return or_(
        PrintJob.stock_status == StockStatus.APPLIED,
        and_(
            PrintJob.stock_status == StockStatus.SKIPPED, PrintJob.deleted_at.is_(None)
        ),
    )


@router.get("")
def get_summary(session: SessionDep) -> Summary:
    spool_count, remaining, initial = session.execute(
        select(
            func.count(Spool.id),
            func.sum(Spool.remaining_grams),
            func.sum(Spool.initial_grams),
        ).where(Spool.deleted_at.is_(None), Spool.is_archived.is_(False))
    ).one()

    job_count = session.scalar(select(func.count(PrintJob.id)).where(spent()))
    total = session.scalar(
        select(func.sum(JobUsage.grams)).join(PrintJob).where(spent())
    )

    # Sin filas, SUM devuelve None: lo tratamos como 0.
    return Summary(
        spool_count=spool_count,
        remaining_grams=remaining or Decimal(0),
        initial_grams=initial or Decimal(0),
        job_count=job_count,
        total_grams=total or Decimal(0),
    )


@router.get("/colors")
def rank_colors(session: SessionDep) -> list[ColorUse]:
    """Colores usados, de más a menos trabajos. Si empatan, por gramos.

    Cuenta también las bobinas archivadas y eliminadas: aunque ya no estén,
    dicen qué colores se usan más.
    """
    ranking: dict[str, ColorUse] = {}
    jobs: dict[str, set[int]] = {}

    def add(key: str, material: str, name: str, hex_: str, job_id: int, grams: Decimal):
        color = ranking.setdefault(
            key,
            ColorUse(
                color_key=key,
                material=material,
                color_name=name,
                color_hex=hex_,
                job_count=0,
                total_grams=Decimal(0),
            ),
        )
        # El último añadido da el nombre y el tono que se muestran.
        color.material, color.color_name, color.color_hex = material, name, hex_
        color.total_grams += grams
        # Un conjunto no repite: si un trabajo gastó dos bobinas del mismo color,
        # cuenta una sola vez.
        jobs.setdefault(key, set()).add(job_id)
        color.job_count = len(jobs[key])

    # Trabajos ya contados: no tienen bobina, solo el nombre del filamento.
    skipped = session.scalars(
        select(JobUsage)
        .join(PrintJob)
        .where(spent(), PrintJob.stock_status == StockStatus.SKIPPED)
        .order_by(JobUsage.id)
    )
    for usage in skipped:
        # «PLA Azul claro» se separa en «PLA» y «Azul claro».
        material, _, name = usage.filament.partition(" ")
        hex_ = usage.color_hex or UNKNOWN_COLOR
        key = usage.filament.casefold()
        add(key, material, name, hex_, usage.job_id, usage.grams)

    # Trabajos descontados: van después porque los datos de la bobina, escritos
    # por el usuario, son mejores que los de la impresora.
    uses = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, uses.c.job_id, uses.c.delta_grams)
        .join(uses, uses.c.spool_id == Spool.id)
        .order_by(Spool.id)
    )
    for spool, job_id, delta in rows:
        add(
            spool.color_key,
            spool.material,
            spool.color_name,
            spool.color_hex,
            job_id,
            -delta,
        )

    return sorted(
        ranking.values(), key=lambda c: (c.job_count, c.total_grams), reverse=True
    )


@router.get("/restock")
def list_restock(session: SessionDep) -> list[ColorToRestock]:
    """Colores que conviene pedir, primero los que se usan en más trabajos.

    Suma todas las bobinas en uso de cada color. Las archivadas cuentan como
    terminadas, y las eliminadas no cuentan: así se quita un color de la lista.
    """
    spools = session.scalars(
        select(Spool).where(Spool.deleted_at.is_(None)).order_by(Spool.id)
    )
    groups: dict[str, list[Spool]] = {}
    for spool in spools:
        groups.setdefault(spool.color_key, []).append(spool)
    job_counts = {color.color_key: color.job_count for color in rank_colors(session)}

    restock = []
    for key, group in groups.items():
        remaining = sum(
            (spool.remaining_grams for spool in group if not spool.is_archived),
            Decimal(0),
        )
        full_spool = max(spool.initial_grams for spool in group)
        if remaining <= full_spool * RESTOCK_SHARE:
            newest = group[-1]
            restock.append(
                ColorToRestock(
                    color_key=key,
                    material=newest.material,
                    color_name=newest.color_name,
                    color_hex=newest.color_hex,
                    remaining_grams=remaining,
                    job_count=job_counts.get(key, 0),
                )
            )
    # El signo menos ordena los trabajos de más a menos.
    return sorted(restock, key=lambda c: (-c.job_count, c.remaining_grams))
