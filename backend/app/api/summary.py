"""Rutas del resumen: lo que queda, el gasto, el ranking y qué reponer."""

from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.orm import Session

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
    # Lo que costó el filamento gastado; None si ninguna bobina tiene precio.
    money_spent: Decimal | None
    spools_price: Decimal | None  # Lo pagado por las bobinas, gastadas o no.
    print_minutes: int  # Tiempo de todas las impresiones, también las fallidas.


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


def money_spent(session: Session, total_grams: Decimal) -> Decimal | None:
    """Calcula lo que costó el filamento gastado, no lo que costaron las bobinas.

    Si se sabe de qué bobina salió, se usa su precio por gramo. Para el resto,
    como los trabajos ya contados, el precio medio de las bobinas que tienes.
    """
    taken = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, taken.c.delta_grams)
        .join(taken, taken.c.spool_id == Spool.id)
        .where(Spool.price.is_not(None))
    )
    money = known_grams = Decimal(0)
    for spool, delta in rows:
        money += -delta * spool.price / spool.initial_grams
        known_grams -= delta

    price, grams = session.execute(
        select(func.sum(Spool.price), func.sum(Spool.initial_grams)).where(
            Spool.price.is_not(None), Spool.deleted_at.is_(None)
        )
    ).one()
    if price is not None:
        money += (total_grams - known_grams) * price / grams
    elif known_grams == 0:
        return None
    return money.quantize(Decimal("0.01"), ROUND_HALF_UP)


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

    # Las archivadas también se compraron. Las eliminadas no cuentan: suelen ser
    # errores o pruebas.
    spools_price = session.scalar(
        select(func.sum(Spool.price)).where(Spool.deleted_at.is_(None))
    )
    # No importa si se han descontado: el tiempo de impresión es el mismo.
    jobs = session.scalars(select(PrintJob).where(PrintJob.deleted_at.is_(None)))
    print_minutes = sum(job.duration_minutes or 0 for job in jobs)

    # Sin filas, SUM devuelve None: lo tratamos como 0.
    total = total or Decimal(0)
    return Summary(
        spool_count=spool_count,
        remaining_grams=remaining or Decimal(0),
        initial_grams=initial or Decimal(0),
        job_count=job_count,
        total_grams=total,
        money_spent=money_spent(session, total),
        spools_price=spools_price,
        print_minutes=print_minutes,
    )


@router.get("/colors")
def rank_colors(session: SessionDep) -> list[ColorUse]:
    """Colores usados, de más a menos trabajos. Si empatan, por gramos.

    Cuenta también las bobinas archivadas y eliminadas: aunque ya no estén,
    dicen qué colores se usan más.
    """
    # Cada uso es (material, color, tono, trabajo, gramos). Primero, los trabajos
    # ya contados: no tienen bobina, solo el nombre del filamento.
    uses = []
    skipped = session.scalars(
        select(JobUsage)
        .join(PrintJob)
        .where(spent(), PrintJob.stock_status == StockStatus.SKIPPED)
        .order_by(JobUsage.id)
    )
    for usage in skipped:
        # «PLA Azul claro» se separa en «PLA» y «Azul claro».
        material, _, name = usage.filament.partition(" ")
        color_hex = usage.color_hex or UNKNOWN_COLOR
        uses.append((material, name, color_hex, usage.job_id, usage.grams))

    taken = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, taken.c.job_id, taken.c.delta_grams)
        .join(taken, taken.c.spool_id == Spool.id)
        .order_by(Spool.id)
    )
    for spool, job_id, delta in rows:
        uses.append((spool.material, spool.color_name, spool.color_hex, job_id, -delta))

    groups: dict[str, list[tuple]] = {}
    for use in uses:
        material, name, *_ = use
        groups.setdefault(f"{material} {name}".casefold(), []).append(use)

    ranking = []
    for key, group in groups.items():
        # El último da el nombre y el tono: si hay bobina, son los del usuario.
        material, name, color_hex, *_ = group[-1]
        ranking.append(
            ColorUse(
                color_key=key,
                material=material,
                color_name=name,
                color_hex=color_hex,
                # Un conjunto no repite: si un trabajo gastó dos bobinas del
                # mismo color, cuenta una sola vez.
                job_count=len({job_id for *_, job_id, _ in group}),
                total_grams=sum(grams for *_, grams in group),
            )
        )
    return sorted(ranking, key=lambda c: (c.job_count, c.total_grams), reverse=True)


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
