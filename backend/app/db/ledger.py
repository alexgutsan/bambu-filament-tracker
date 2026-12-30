"""Libro de movimientos: el único lugar que cambia los gramos de una bobina.

Las funciones no guardan por sí solas: se llaman dentro de una transacción
(`with Session(engine) as session, session.begin():`). Si algo falla, se
deshace todo y nunca queda un descuento a medias.
"""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Subquery, func, select, update
from sqlalchemy.orm import Session

from app.db.models import (
    JobUsage,
    LedgerEntry,
    LedgerType,
    Printer,
    PrintJob,
    PrintResult,
    Spool,
    StockStatus,
    now,
)
from app.domain.consumption import (
    Consumption,
    MissingGramsError,
    NotFoundError,
    StockError,
    show_grams,
    to_grams,
)
from app.language import t

# Cómo se llama cada cosa en los mensajes.
LABELS = {
    Printer: ("la impresora", "printer"),
    PrintJob: ("el trabajo", "job"),
    Spool: ("la bobina", "spool"),
    JobUsage: ("el consumo", "usage"),
}


def _get[T](session: Session, model: type[T], id_: int) -> T:
    """Busca una fila por su id y da un error claro si no existe o se eliminó."""
    row = session.get(model, id_)
    if row is None or getattr(row, "deleted_at", None):
        spanish, english = LABELS[model]
        raise NotFoundError(
            t(f"No existe {spanish} con id {id_}.", f"There is no {english} {id_}.")
        )
    return row


def _label(spool: Spool) -> str:
    """Nombre de la bobina para los mensajes, por ejemplo «PLA negro»."""
    return f"{spool.material} {spool.color_name}"


def _add_entry(
    session: Session,
    spool: Spool,
    type_: LedgerType,
    delta: Decimal,
    note: str,
    job: PrintJob | None = None,
) -> None:
    """Anota un movimiento y actualiza la bobina: siempre las dos cosas juntas."""
    if spool.remaining_grams + delta < 0:
        raise StockError(
            t(
                f"A la bobina {_label(spool)} solo le quedan "
                f"{show_grams(spool.remaining_grams)}.",
                f"The {_label(spool)} spool only has "
                f"{show_grams(spool.remaining_grams)} left.",
            )
        )
    session.add(
        LedgerEntry(
            spool_id=spool.id,
            job_id=job.id if job else None,
            type=type_,
            delta_grams=delta,
            note=note,
        )
    )
    spool.remaining_grams += delta


def create_spool(
    session: Session,
    *,
    material: str,
    color_name: str,
    color_hex: str,
    brand: str,
    initial_grams: Decimal | int | float | str,
    store: str | None = None,
    purchase_date: date | None = None,
    price: Decimal | None = None,
) -> Spool:
    """Da de alta una bobina y anota sus gramos iniciales como primer movimiento."""
    grams = to_grams(initial_grams)
    if grams == 0:
        raise StockError(
            t(
                "Una bobina nueva debe tener más de 0 g.",
                "A new spool must have more than 0 g.",
            )
        )

    spool = Spool(
        material=material,
        color_name=color_name,
        color_hex=color_hex,
        brand=brand,
        store=store,
        purchase_date=purchase_date,
        price=price,
        initial_grams=grams,
        remaining_grams=Decimal("0.00"),  # El movimiento inicial la llena.
    )
    session.add(spool)
    session.flush()  # Envía la bobina a la base de datos para obtener su id.
    _add_entry(
        session, spool, LedgerType.INITIAL, grams, t("Alta de la bobina", "Spool added")
    )
    return spool


def register_job(
    session: Session,
    *,
    printer_id: int,
    external_job_id: str,
    name: str,
    finished_at: datetime,
    result: PrintResult,
    consumptions: list[Consumption],
    started_at: datetime | None = None,
) -> tuple[PrintJob, bool]:
    """Guarda un trabajo, todavía sin descontar.

    Devuelve el trabajo y si es nuevo. Si ya existía, lo devuelve sin tocar
    sus gramos ni su estado, aunque esté eliminado: así no reaparece cada vez
    que se trae el historial.
    """
    if not external_job_id.strip():
        raise StockError(
            t("El trabajo necesita un identificador.", "The job needs an identifier.")
        )
    _get(session, Printer, printer_id)

    existing = session.scalar(
        select(PrintJob).where(
            PrintJob.printer_id == printer_id,
            PrintJob.external_job_id == external_job_id,
        )
    )
    if existing:
        # Lo único que se completa: antes no se guardaba la hora de inicio.
        if existing.started_at is None:
            existing.started_at = started_at
        return existing, False

    usages = [
        JobUsage(
            filament=consumption.filament,
            color_hex=consumption.color_hex,
            grams=consumption.grams,
        )
        for consumption in consumptions
    ]
    job = PrintJob(
        printer_id=printer_id,
        external_job_id=external_job_id,
        name=name,
        started_at=started_at,
        finished_at=finished_at,
        result=result,
        stock_status=StockStatus.PENDING,
        usages=usages,
    )
    session.add(job)
    session.flush()
    return job, True


def apply_job(
    session: Session, job_id: int, spools_by_usage: dict[int, list[int]]
) -> None:
    """Descuenta un trabajo que no lo esté ya.

    `spools_by_usage` indica las bobinas de cada consumo, en el orden en que se
    usaron: {id_consumo: [id_bobina, ...]}. Lo normal es que haya una sola. Si
    se acabó durante la impresión, la siguiente aporta los gramos que faltan.
    """
    job = _get(session, PrintJob, job_id)
    if job.stock_status == StockStatus.APPLIED:
        raise StockError(
            t("Este trabajo ya está descontado.", "This job is already deducted.")
        )
    every_usage_present = set(spools_by_usage) == {usage.id for usage in job.usages}
    if not every_usage_present or not all(spools_by_usage.values()):
        raise StockError(
            t(
                "Hay que elegir una bobina para cada filamento del trabajo.",
                "Choose a spool for each filament of the job.",
            )
        )

    for usage in job.usages:
        _consume(session, job, usage, spools_by_usage[usage.id])
    job.stock_status = StockStatus.APPLIED


def _consume(
    session: Session, job: PrintJob, usage: JobUsage, spool_ids: list[int]
) -> None:
    """Reparte un consumo entre sus bobinas, vaciando cada una antes de seguir."""
    missing = usage.grams

    for spool_id in spool_ids:
        spool = _get(session, Spool, spool_id)
        taken = min(missing, spool.remaining_grams)
        # Los ajustes posteriores se aplican a la última bobina usada.
        if taken > 0 or spool_id == spool_ids[0]:
            usage.spool_id = spool.id
        if taken > 0:
            _add_entry(
                session,
                spool,
                LedgerType.CONSUMPTION,
                -taken,
                job.name,
                job,
            )
            missing -= taken

    if missing > 0:
        raise MissingGramsError(
            t(
                f"Faltan {show_grams(missing)} para «{usage.filament}». Añade la "
                "bobina con la que continuaste o corrige los gramos de la que "
                "elegiste.",
                f"“{usage.filament}” is {show_grams(missing)} short. Add the spool "
                "you continued with, or correct the grams of the one you chose.",
            ),
            usage.id,
        )


def add_manual_job(
    session: Session,
    *,
    printer_id: int,
    name: str,
    finished_at: datetime,
    grams_by_spool: list[tuple[int, Decimal]],
) -> None:
    """Guarda un trabajo escrito a mano y lo descuenta en el momento.

    `grams_by_spool` contiene parejas (id_bobina, gramos). No hace falta
    confirmar nada después: el usuario ya ha dicho de qué bobina salió.
    """
    consumptions = []
    for spool_id, grams in grams_by_spool:
        spool = _get(session, Spool, spool_id)
        consumptions.append(Consumption(_label(spool), grams, spool.color_hex))
    job, _ = register_job(
        session,
        printer_id=printer_id,
        external_job_id=f"manual-{uuid4()}",  # Un identificador que no se repite.
        name=name,
        finished_at=finished_at,
        result=PrintResult.SUCCESS,
        consumptions=consumptions,
    )
    # Los consumos se guardan en el mismo orden en que llegan.
    pairs = zip(job.usages, grams_by_spool, strict=True)
    apply_job(session, job.id, {usage.id: [spool_id] for usage, (spool_id, _) in pairs})


def skip_job(session: Session, job_id: int) -> None:
    """Marca un trabajo como ya contado: no descuenta nada de las bobinas.

    Es para los trabajos anteriores al inventario. Si alguien apunta que a una
    bobina le quedan 300 g, lo que gastaron antes ya está restado.
    """
    job = _get(session, PrintJob, job_id)
    if job.stock_status == StockStatus.APPLIED:
        raise StockError(
            t(
                "Este trabajo está descontado. Reviértelo primero.",
                "This job is deducted. Undo the deduction first.",
            )
        )
    job.stock_status = StockStatus.SKIPPED


def skip_pending_jobs(session: Session, printer_id: int) -> None:
    """Marca como ya contados todos los trabajos sin descontar."""
    _get(session, Printer, printer_id)
    session.execute(
        update(PrintJob)
        .where(
            PrintJob.printer_id == printer_id,
            PrintJob.stock_status == StockStatus.PENDING,
            PrintJob.deleted_at.is_(None),
        )
        .values(stock_status=StockStatus.SKIPPED)
    )


def _taken_by_job(session: Session, job: PrintJob, spool: Spool) -> Decimal:
    """Gramos que un trabajo tiene descontados ahora mismo de una bobina."""
    total = session.scalar(
        select(func.sum(LedgerEntry.delta_grams)).where(
            LedgerEntry.job_id == job.id, LedgerEntry.spool_id == spool.id
        )
    )
    return -(total or Decimal(0))


def grams_by_job_and_spool() -> Subquery:
    """Consulta con una fila por cada trabajo y bobina que ha usado.

    Los trabajos revertidos no salen: sus movimientos en la bobina suman 0.
    """
    total = func.sum(LedgerEntry.delta_grams)
    return (
        select(LedgerEntry.job_id, LedgerEntry.spool_id, total.label("delta_grams"))
        .where(LedgerEntry.job_id.is_not(None))
        .group_by(LedgerEntry.job_id, LedgerEntry.spool_id)
        .having(total != 0)
        .subquery()
    )


def adjust_usage(
    session: Session, usage_id: int, grams: Decimal | int | float | str, reason: str
) -> None:
    """Corrige un consumo ya descontado y anota solo la diferencia."""
    usage = _get(session, JobUsage, usage_id)
    _get(session, PrintJob, usage.job_id)  # Rechaza los eliminados.
    if usage.job.stock_status != StockStatus.APPLIED:
        raise StockError(
            t(
                "Solo se puede ajustar un trabajo que esté descontado.",
                "Only a deducted job can be adjusted.",
            )
        )
    if not reason.strip():
        raise StockError(
            t("Indica el motivo del ajuste.", "Give a reason for the adjustment.")
        )

    corrected = to_grams(grams)
    delta = usage.grams - corrected
    if delta == 0:
        return  # No hay nada que corregir.

    # get_one admite bobinas eliminadas: sus cuentas también deben cuadrar.
    spool = session.get_one(Spool, usage.spool_id)
    # Si el consumo se repartió entre varias bobinas, la última quizá no pueda
    # absorber toda la diferencia. Es raro: pedimos rehacer el descuento.
    if delta > _taken_by_job(session, usage.job, spool):
        raise StockError(
            t(
                "El ajuste devuelve más de lo que salió de la bobina "
                f"{_label(spool)}. Revierte el trabajo y vuelve a confirmarlo.",
                f"The adjustment returns more than was taken from the {_label(spool)} "
                "spool. Undo the deduction and confirm the job again.",
            )
        )
    _add_entry(
        session,
        spool,
        LedgerType.ADJUSTMENT,
        delta,
        f"{reason.strip()} ({t('antes', 'before')}: {show_grams(usage.grams)}; "
        f"{t('ahora', 'now')}: {show_grams(corrected)})",
        usage.job,
    )
    usage.grams = corrected


def set_job_times(session: Session, job_id: int, times: int) -> None:
    """Indica cuántas veces se imprimió un trabajo y multiplica sus gramos.

    Bambu Lab no siempre envía las repeticiones. Si el trabajo ya está
    descontado, la diferencia se anota en la última bobina que usó.
    """
    if times < 1:
        raise StockError(
            t(
                "Un trabajo se imprime al menos una vez.",
                "A job is printed at least once.",
            )
        )
    job = _get(session, PrintJob, job_id)
    for usage in job.usages:
        # Regla de tres sobre los gramos actuales: respeta los ajustes a mano.
        grams = to_grams(usage.grams * times / job.times)
        if job.stock_status == StockStatus.APPLIED:
            note = t(f"Impreso {times}x en total", f"Printed {times}x in total")
            adjust_usage(session, usage.id, grams, note)
        else:
            usage.grams = grams
    job.times = times


def revert_job(session: Session, job_id: int, reason: str) -> None:
    """Devuelve a cada bobina lo que el trabajo le descontó, ajustes incluidos."""
    job = _get(session, PrintJob, job_id)
    if job.stock_status != StockStatus.APPLIED:
        raise StockError(
            t(
                "Solo se puede revertir un trabajo que esté descontado.",
                "Only a deducted job can be undone.",
            )
        )
    if not reason.strip():
        raise StockError(
            t("Indica el motivo de la reversión.", "Give a reason for undoing it.")
        )

    # Suma todos los movimientos del trabajo en cada bobina y anota lo contrario.
    totals = session.execute(
        select(LedgerEntry.spool_id, func.sum(LedgerEntry.delta_grams))
        .where(LedgerEntry.job_id == job.id)
        .group_by(LedgerEntry.spool_id)
    ).all()
    for spool_id, total in totals:
        # Una bobina usada en un descuento anterior ya revertido suma 0.
        if total != 0:
            spool = session.get_one(Spool, spool_id)  # También si se eliminó.
            _add_entry(session, spool, LedgerType.REVERSAL, -total, reason.strip(), job)
    job.stock_status = StockStatus.REVERTED


def correct_spool(
    session: Session, spool_id: int, actual_grams: Decimal | int | str, reason: str
) -> Spool:
    """Corrige lo que queda en una bobina, por ejemplo tras pesarla."""
    spool = _get(session, Spool, spool_id)
    grams = to_grams(actual_grams)
    if not reason.strip():
        raise StockError(
            t("Indica el motivo de la corrección.", "Give a reason for the correction.")
        )

    delta = grams - spool.remaining_grams
    if delta != 0:
        _add_entry(session, spool, LedgerType.ADJUSTMENT, delta, reason.strip())
    return spool


def change_initial_grams(
    session: Session, spool: Spool, initial_grams: Decimal | int | str
) -> None:
    """Corrige los gramos con los que empezó una bobina.

    Lo que queda cambia en la misma cantidad: si eran 750 g y no 1000 g, había
    250 g de menos desde el principio.
    """
    grams = to_grams(initial_grams)
    if grams == 0:
        raise StockError(
            t(
                "Una bobina debe empezar con más de 0 g.",
                "A spool must start with more than 0 g.",
            )
        )

    delta = grams - spool.initial_grams
    if delta != 0:
        before, after = show_grams(spool.initial_grams), show_grams(grams)
        note = t(
            f"Gramos iniciales corregidos: de {before} a {after}",
            f"Initial grams corrected: from {before} to {after}",
        )
        _add_entry(session, spool, LedgerType.ADJUSTMENT, delta, note)
        spool.initial_grams = grams


def delete_spool(session: Session, spool_id: int, reason: str = "") -> None:
    """Elimina una bobina y da de baja lo que le quedaba.

    Sigue en la base de datos, oculta, porque los trabajos que la usaron y sus
    movimientos la necesitan.
    """
    spool = _get(session, Spool, spool_id)
    note = t("Bobina eliminada", "Spool deleted")
    if reason.strip():
        note += f": {reason.strip()}"
    _add_entry(session, spool, LedgerType.ADJUSTMENT, -spool.remaining_grams, note)
    spool.deleted_at = now()


def delete_job(session: Session, job_id: int, return_grams: bool) -> None:
    """Elimina un trabajo. Si estaba descontado, puede devolver antes sus gramos."""
    job = _get(session, PrintJob, job_id)
    if return_grams and job.stock_status == StockStatus.APPLIED:
        note = t(f"Trabajo eliminado: {job.name}", f"Job deleted: {job.name}")
        revert_job(session, job_id, note)
    job.deleted_at = now()
