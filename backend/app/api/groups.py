"""Rutas de los grupos de trabajos. Solo informan: nunca cambian el stock."""

from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.api.dependencies import SessionDep, Text
from app.db.costs import cost_by_job, round_money
from app.db.models import JobGroup, PrintJob
from app.domain.consumption import NotFoundError, StockError
from app.language import t

router = APIRouter(prefix="/api/job-groups", tags=["Grupos de trabajos"])


class GroupData(BaseModel):
    """Lo que envía la interfaz al crear o editar un grupo."""

    name: Text
    job_ids: set[int]


class GroupRead(BaseModel):
    """Un grupo con la suma de sus trabajos, también los fallidos."""

    id: int
    name: str
    total_grams: Decimal
    cost: Decimal | None  # None si ninguna bobina tiene precio.
    print_minutes: int | None  # None si no se sabe el tiempo de ninguno.


@router.get("")
def list_groups(session: SessionDep) -> list[GroupRead]:
    """Grupos con algún trabajo. Si se eliminan todos, el grupo deja de salir."""
    jobs = session.scalars(
        select(PrintJob)
        .where(PrintJob.group_id.is_not(None), PrintJob.deleted_at.is_(None))
        .options(selectinload(PrintJob.usages))
    )
    jobs_by_group: dict[int, list[PrintJob]] = {}
    for job in jobs:
        jobs_by_group.setdefault(job.group_id, []).append(job)

    costs = cost_by_job(session)
    groups = []
    for group in session.scalars(select(JobGroup).order_by(JobGroup.id)):
        members = jobs_by_group.get(group.id)
        if members is None:
            continue
        # Se suma sin redondear y se redondea al final, para no perder céntimos.
        known_costs = [
            cost for job in members if (cost := costs.get(job.id)) is not None
        ]
        minutes = [
            job.duration_minutes for job in members if job.duration_minutes is not None
        ]
        groups.append(
            GroupRead(
                id=group.id,
                name=group.name,
                total_grams=sum(
                    (usage.grams for job in members for usage in job.usages), Decimal(0)
                ),
                cost=round_money(sum(known_costs)) if known_costs else None,
                print_minutes=sum(minutes) if minutes else None,
            )
        )
    return groups


def find_group(session: Session, group_id: int) -> JobGroup:
    group = session.get(JobGroup, group_id)
    if group is None:
        raise NotFoundError(
            t("Este grupo ya no existe.", "This group no longer exists.")
        )
    return group


def release_jobs(session: Session, group: JobGroup) -> None:
    """Deja sueltos los trabajos de un grupo."""
    session.execute(
        update(PrintJob).where(PrintJob.group_id == group.id).values(group_id=None)
    )


def set_jobs(session: Session, group: JobGroup, job_ids: set[int]) -> None:
    """Pone en el grupo exactamente estos trabajos."""
    if len(job_ids) < 2:
        raise StockError(t("Elige al menos dos trabajos.", "Choose at least two jobs."))
    release_jobs(session, group)
    jobs = session.scalars(
        select(PrintJob).where(PrintJob.id.in_(job_ids), PrintJob.deleted_at.is_(None))
    ).all()
    if len(jobs) != len(job_ids):
        raise NotFoundError(
            t(
                "Alguno de los trabajos ya no existe.",
                "One of the jobs no longer exists.",
            )
        )
    for job in jobs:
        # Si estuviera en dos grupos, sus gramos se sumarían dos veces.
        if job.group_id is not None:
            raise StockError(
                t(
                    f"«{job.name}» ya está en otro grupo.",
                    f"“{job.name}” is already in another group.",
                )
            )
        job.group_id = group.id


@router.post("", status_code=204)
def create_group(data: GroupData, session: SessionDep) -> None:
    group = JobGroup(name=data.name)
    session.add(group)
    session.flush()  # Obtiene el id que asigna la base de datos.
    set_jobs(session, group, data.job_ids)


@router.put("/{group_id}", status_code=204)
def update_group(group_id: int, data: GroupData, session: SessionDep) -> None:
    group = find_group(session, group_id)
    group.name = data.name
    set_jobs(session, group, data.job_ids)


@router.delete("/{group_id}", status_code=204)
def delete_group(group_id: int, session: SessionDep) -> None:
    """Deshace el grupo. Sus trabajos siguen en la lista, sueltos."""
    group = find_group(session, group_id)
    release_jobs(session, group)
    session.delete(group)
