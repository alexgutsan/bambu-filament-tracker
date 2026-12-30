"""Rutas de las revisiones de la impresora."""

from datetime import date
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.dependencies import SessionDep
from app.db.models import MaintenanceDone, Printer, PrintJob
from app.domain.consumption import NotFoundError, StockError
from app.domain.maintenance import GUIDE_URL, SOON, TASKS, Usage, check
from app.language import t

router = APIRouter(prefix="/api/printers/{printer_id}/maintenance", tags=["Revisiones"])

# El uso diario se calcula con los últimos dos meses, para que refleje el de ahora.
RECENT_DAYS = 60


class DoneRead(BaseModel):
    id: int
    done_on: date


class TaskRead(BaseModel):
    id: str
    name: str
    every: str
    steps: list[str]
    url: str
    history: list[DoneRead]  # Primero, la más reciente.
    progress: float  # Parte del plazo que ha pasado: 1 es que ya toca.
    status: Literal["ok", "soon", "due"]
    remaining: str


class MaintenanceRead(BaseModel):
    guide_url: str
    hours_per_day: float
    # Desde cuándo cuenta una revisión que nunca se ha hecho.
    counted_from: date
    tasks: list[TaskRead]


class DoneRequest(BaseModel):
    done_on: date


def find_printer(session: SessionDep, printer_id: int) -> Printer:
    printer = session.get(Printer, printer_id)
    if printer is None:
        raise NotFoundError(
            t("Esta impresora no existe.", "This printer does not exist.")
        )
    return printer


@router.get("")
def list_tasks(printer_id: int, session: SessionDep) -> MaintenanceRead:
    """Revisiones, primero las que antes tocan."""
    printer = find_printer(session, printer_id)
    today = date.today()
    jobs = session.scalars(
        select(PrintJob)
        .where(PrintJob.printer_id == printer_id, PrintJob.deleted_at.is_(None))
        .options(selectinload(PrintJob.usages))
    ).all()
    # De cada trabajo: día en hora local, horas y gramos.
    work = [
        (
            job.finished_at.astimezone().date(),
            (job.duration_minutes or 0) / 60,
            float(sum(usage.grams for usage in job.usages)),
        )
        for job in jobs
    ]
    first_day = min(
        (day for day, _, _ in work), default=printer.created_at.astimezone().date()
    )
    # Si una revisión nunca se ha hecho, se cuenta desde el estreno de la
    # impresora. Si no se sabe cuándo fue, desde el primer trabajo.
    counted_from = printer.acquired_on or first_day
    recent_days = max(1, min(RECENT_DAYS, (today - first_day).days))
    recent_hours = sum(h for day, h, _ in work if (today - day).days <= recent_days)
    hours_per_day = recent_hours / recent_days

    done = session.scalars(
        select(MaintenanceDone)
        .where(MaintenanceDone.printer_id == printer_id)
        .order_by(MaintenanceDone.done_on.desc())
    ).all()

    tasks = []
    for task in TASKS:
        history = [
            DoneRead(id=row.id, done_on=row.done_on)
            for row in done
            if row.task == task.id
        ]
        last = history[0].done_on if history else None
        # El día de la revisión no cuenta: no se sabe qué se imprimió después.
        since = [w for w in work if last is None or w[0] > last]
        usage = Usage(
            days=(today - (last or counted_from)).days,
            hours=sum(hours for _, hours, _ in since),
            grams=sum(grams for _, _, grams in since),
        )
        progress, remaining = check(task, usage, hours_per_day)
        status = "due" if progress >= 1 else "soon" if progress >= SOON else "ok"
        tasks.append(
            TaskRead(
                id=task.id,
                name=t(*task.name),
                every=t(*task.every),
                steps=[t(*step) for step in task.steps],
                url=task.url,
                history=history,
                progress=progress,
                status=status,
                remaining=remaining,
            )
        )
    tasks.sort(key=lambda task: task.progress, reverse=True)
    return MaintenanceRead(
        guide_url=GUIDE_URL,
        hours_per_day=hours_per_day,
        counted_from=counted_from,
        tasks=tasks,
    )


@router.post("/{task_id}", status_code=204)
def add_done(
    printer_id: int, task_id: str, data: DoneRequest, session: SessionDep
) -> None:
    """Apunta un día en que se hizo una revisión."""
    find_printer(session, printer_id)
    if task_id not in {task.id for task in TASKS}:
        raise NotFoundError(
            t("Esta revisión no existe.", "This maintenance task does not exist.")
        )
    if data.done_on > date.today():
        raise StockError(
            t(
                "La fecha de la revisión no puede ser futura.",
                "The maintenance date cannot be in the future.",
            )
        )
    repeated = select(MaintenanceDone).where(
        MaintenanceDone.printer_id == printer_id,
        MaintenanceDone.task == task_id,
        MaintenanceDone.done_on == data.done_on,
    )
    if session.scalar(repeated):
        raise StockError(
            t(
                "Esta revisión ya está apuntada ese día.",
                "This task is already logged on that day.",
            )
        )
    session.add(
        MaintenanceDone(printer_id=printer_id, task=task_id, done_on=data.done_on)
    )


@router.delete("/{done_id}", status_code=204)
def delete_done(printer_id: int, done_id: int, session: SessionDep) -> None:
    """Borra una fecha apuntada por error. El plazo vuelve a contar desde la anterior.

    Se borra de verdad: no afecta al stock, así que no hace falta conservarla.
    """
    row = session.get(MaintenanceDone, done_id)
    if row is None or row.printer_id != printer_id:
        raise NotFoundError(
            t(
                "Esta fecha ya no está en el historial.",
                "This date is no longer in the history.",
            )
        )
    session.delete(row)
