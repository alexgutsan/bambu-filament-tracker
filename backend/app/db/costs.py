"""Cuánto cuesta el filamento de cada trabajo. Solo lee: no cambia el stock."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import ledger
from app.db.models import JobUsage, Spool


def round_money(value: Decimal) -> Decimal:
    """Redondea a céntimos."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def cost_by_job(session: Session) -> dict[int, Decimal | None]:
    """Coste de cada trabajo, sin redondear. None si no hay precios para saberlo.

    Si se sabe de qué bobina salió el filamento, se usa su precio por gramo. Para
    el resto, como los trabajos sin descontar o ya contados, el precio medio de
    las bobinas que tienes.
    """
    money: dict[int, Decimal] = {}
    known_grams: dict[int, Decimal] = {}
    taken = ledger.grams_by_job_and_spool()
    rows = session.execute(
        select(Spool, taken.c.job_id, taken.c.delta_grams)
        .join(taken, taken.c.spool_id == Spool.id)
        .where(Spool.price.is_not(None))
    )
    for spool, job_id, delta in rows:
        cost = -delta * spool.price / spool.initial_grams
        money[job_id] = money.get(job_id, Decimal(0)) + cost
        known_grams[job_id] = known_grams.get(job_id, Decimal(0)) - delta

    price, grams = session.execute(
        select(func.sum(Spool.price), func.sum(Spool.initial_grams)).where(
            Spool.price.is_not(None), Spool.deleted_at.is_(None)
        )
    ).one()

    costs: dict[int, Decimal | None] = {}
    totals = select(JobUsage.job_id, func.sum(JobUsage.grams)).group_by(JobUsage.job_id)
    for job_id, total in session.execute(totals):
        cost = money.get(job_id)
        if price is not None:
            rest = total - known_grams.get(job_id, Decimal(0))
            cost = (cost or Decimal(0)) + rest * price / grams
        costs[job_id] = cost
    return costs
