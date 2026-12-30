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


def _get[T](session: Session, model: type[T], id_: int, label: str) -> T:
    """Busca una fila por su id y da un error claro si no existe o se eliminó."""
    row = session.get(model, id_)
    if row is None or getattr(row, "deleted_at", None):
        raise NotFoundError(f"No existe {label} con id {id_}.")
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
            f"A la bobina {_label(spool)} solo le quedan "
            f"{show_grams(spool.remaining_grams)}."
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
        raise StockError("Una bobina nueva debe tener más de 0 g.")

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
    _add_entry(session, spool, LedgerType.INITIAL, grams, "Alta de la bobina")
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
        raise StockError("El trabajo necesita un identificador.")
    _get(session, Printer, printer_id, "la impresora")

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
    job = _get(session, PrintJob, job_id, "el trabajo")
    if job.stock_status == StockStatus.APPLIED:
        raise StockError("Este trabajo ya está descontado.")
    every_usage_present = set(spools_by_usage) == {usage.id for usage in job.usages}
    if not every_usage_present or not all(spools_by_usage.values()):
        raise StockError("Hay que elegir una bobina para cada filamento del trabajo.")

    for usage in job.usages:
        _consume(session, job, usage, spools_by_usage[usage.id])
    job.stock_status = StockStatus.APPLIED


def _consume(
    session: Session, job: PrintJob, usage: JobUsage, spool_ids: list[int]
) -> None:
    """Reparte un consumo entre sus bobinas, vaciando cada una antes de seguir."""
    missing = usage.grams

    for spool_id in spool_ids:
        spool = _get(session, Spool, spool_id, "la bobina")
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
            f"Faltan {show_grams(missing)} para «{usage.filament}». Añade la bobina "
            "con la que continuaste o corrige los gramos de la que elegiste.",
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
        spool = _get(session, Spool, spool_id, "la bobina")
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
    job = _get(session, PrintJob, job_id, "el trabajo")
    if job.stock_status == StockStatus.APPLIED:
        raise StockError("Este trabajo está descontado. Reviértelo primero.")
    job.stock_status = StockStatus.SKIPPED


def skip_pending_jobs(session: Session, printer_id: int) -> None:
    """Marca como ya contados todos los trabajos sin descontar."""
    _get(session, Printer, printer_id, "la impresora")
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
    usage = _get(session, JobUsage, usage_id, "el consumo")
    _get(session, PrintJob, usage.job_id, "el trabajo")  # Rechaza los eliminados.
    if usage.job.stock_status != StockStatus.APPLIED:
        raise StockError("Solo se puede ajustar un trabajo que esté descontado.")
    if not reason.strip():
        raise StockError("Indica el motivo del ajuste.")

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
            f"El ajuste devuelve más de lo que salió de la bobina {_label(spool)}. "
            "Revierte el trabajo y vuelve a confirmarlo."
        )
    _add_entry(
        session,
        spool,
        LedgerType.ADJUSTMENT,
        delta,
        f"{reason.strip()} (antes: {show_grams(usage.grams)}; "
        f"ahora: {show_grams(corrected)})",
        usage.job,
    )
    usage.grams = corrected


def set_job_times(session: Session, job_id: int, times: int) -> None:
    """Indica cuántas veces se imprimió un trabajo y multiplica sus gramos.

    Bambu Lab no siempre envía las repeticiones. Si el trabajo ya está
    descontado, la diferencia se anota en la última bobina que usó.
    """
    if times < 1:
        raise StockError("Un trabajo se imprime al menos una vez.")
    job = _get(session, PrintJob, job_id, "el trabajo")
    for usage in job.usages:
        # Regla de tres sobre los gramos actuales: respeta los ajustes a mano.
        grams = to_grams(usage.grams * times / job.times)
        if job.stock_status == StockStatus.APPLIED:
            adjust_usage(session, usage.id, grams, f"Impreso {times}x en total")
        else:
            usage.grams = grams
    job.times = times


def revert_job(session: Session, job_id: int, reason: str) -> None:
    """Devuelve a cada bobina lo que el trabajo le descontó, ajustes incluidos."""
    job = _get(session, PrintJob, job_id, "el trabajo")
    if job.stock_status != StockStatus.APPLIED:
        raise StockError("Solo se puede revertir un trabajo que esté descontado.")
    if not reason.strip():
        raise StockError("Indica el motivo de la reversión.")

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
    spool = _get(session, Spool, spool_id, "la bobina")
    grams = to_grams(actual_grams)
    if not reason.strip():
        raise StockError("Indica el motivo de la corrección.")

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
        raise StockError("Una bobina debe empezar con más de 0 g.")

    delta = grams - spool.initial_grams
    if delta != 0:
        note = (
            f"Gramos iniciales corregidos: de {show_grams(spool.initial_grams)} "
            f"a {show_grams(grams)}"
        )
        _add_entry(session, spool, LedgerType.ADJUSTMENT, delta, note)
        spool.initial_grams = grams


def delete_spool(session: Session, spool_id: int, reason: str = "") -> None:
    """Elimina una bobina y da de baja lo que le quedaba.

    Sigue en la base de datos, oculta, porque los trabajos que la usaron y sus
    movimientos la necesitan.
    """
    spool = _get(session, Spool, spool_id, "la bobina")
    note = "Bobina eliminada"
    if reason.strip():
        note += f": {reason.strip()}"
    _add_entry(session, spool, LedgerType.ADJUSTMENT, -spool.remaining_grams, note)
    spool.deleted_at = now()


def delete_job(session: Session, job_id: int, return_grams: bool) -> None:
    """Elimina un trabajo. Si estaba descontado, puede devolver antes sus gramos."""
    job = _get(session, PrintJob, job_id, "el trabajo")
    if return_grams and job.stock_status == StockStatus.APPLIED:
        revert_job(session, job_id, f"Trabajo eliminado: {job.name}")
    job.deleted_at = now()
