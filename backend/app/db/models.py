"""Tablas de la base de datos. Cada clase es una tabla y cada atributo, una columna."""

from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    MetaData,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.db.types import TwoDecimals, UtcDateTime
from app.domain.colors import color_key


class PrintResult(StrEnum):
    """Cómo terminó la impresión."""

    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StockStatus(StrEnum):
    """Qué ha pasado con el stock de un trabajo."""

    PENDING = "pending"  # Importado, sin descontar
    APPLIED = "applied"  # Descontado
    REVERTED = "reverted"  # Se descontó y luego se devolvió
    # No toca las bobinas: sus gramos ya se apuntaron con este trabajo gastado
    SKIPPED = "skipped"


class LedgerType(StrEnum):
    """Motivo de un movimiento de stock."""

    INITIAL = "initial"
    CONSUMPTION = "consumption"
    ADJUSTMENT = "adjustment"
    REVERSAL = "reversal"


def text_enum(enum_class: type[StrEnum]) -> Enum:
    """Guarda el valor como texto; la base de datos rechaza los desconocidos."""
    return Enum(
        enum_class,
        native_enum=False,
        create_constraint=True,
        name=enum_class.__name__.lower(),
        values_callable=lambda members: [member.value for member in members],
    )


def now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    # Da nombres previsibles a las restricciones, necesarios para migrarlas después.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class Printer(Base):
    __tablename__ = "printers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    model: Mapped[str]
    # Primer día con la impresora. Las revisiones se cuentan desde ahí.
    acquired_on: Mapped[date | None]
    connection_mode: Mapped[str] = mapped_column(default="manual")
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)


class MaintenanceDone(Base):
    """Cada vez que se hizo una revisión de una impresora."""

    __tablename__ = "maintenance_done"
    __table_args__ = (UniqueConstraint("printer_id", "task", "done_on"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    printer_id: Mapped[int] = mapped_column(ForeignKey("printers.id"))
    task: Mapped[str]  # El id de la revisión en app/domain/maintenance.py.
    done_on: Mapped[date]


class Spool(Base):
    """Bobina. Se crea con `ledger.create_spool`, que anota sus gramos iniciales."""

    __tablename__ = "spools"
    __table_args__ = (
        CheckConstraint("initial_grams > 0", name="initial_grams_positive"),
        CheckConstraint("price >= 0", name="price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    material: Mapped[str]
    color_name: Mapped[str]
    color_hex: Mapped[str]
    brand: Mapped[str]
    store: Mapped[str | None]
    purchase_date: Mapped[date | None]
    price: Mapped[Decimal | None] = mapped_column(TwoDecimals)
    initial_grams: Mapped[Decimal] = mapped_column(TwoDecimals)
    # Solo lo modifica app/db/ledger.py, junto con su movimiento.
    remaining_grams: Mapped[Decimal] = mapped_column(TwoDecimals)
    is_archived: Mapped[bool] = mapped_column(default=False)
    # Con fecha, la bobina está eliminada: no se muestra, pero conserva su historial.
    deleted_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)

    @property
    def color_key(self) -> str:
        """Igual en todas las bobinas del mismo material y color."""
        return color_key(f"{self.material} {self.color_name}")


class JobGroup(Base):
    """Varias impresiones que forman una misma cosa. Solo sirve para informar."""

    __tablename__ = "job_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]


class PrintJob(Base):
    """Trabajo de impresión importado."""

    __tablename__ = "print_jobs"
    __table_args__ = (
        # Impide guardar dos veces el mismo trabajo de la misma impresora.
        UniqueConstraint("printer_id", "external_job_id"),
        CheckConstraint("times >= 1", name="times_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    printer_id: Mapped[int] = mapped_column(ForeignKey("printers.id"))
    external_job_id: Mapped[str]
    name: Mapped[str]
    # Vacía en los trabajos a mano y en los traídos antes de guardar este dato.
    started_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    finished_at: Mapped[datetime] = mapped_column(UtcDateTime)
    result: Mapped[PrintResult] = mapped_column(text_enum(PrintResult))
    stock_status: Mapped[StockStatus] = mapped_column(
        text_enum(StockStatus), default=StockStatus.PENDING
    )
    # Veces que se imprimió. Los gramos de sus consumos ya son los de todas.
    times: Mapped[int] = mapped_column(default=1)
    # Vacío si el trabajo va suelto. No puede estar en dos grupos.
    group_id: Mapped[int | None] = mapped_column(ForeignKey("job_groups.id"))
    # Con fecha, el trabajo está eliminado, igual que en las bobinas.
    deleted_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)

    @property
    def duration_minutes(self) -> int | None:
        """Lo que tardó, o cuánto llevaba al fallar, sumando todas las veces.

        None si no se sabe.
        """
        if self.started_at is None or self.started_at > self.finished_at:
            return None
        once = round((self.finished_at - self.started_at).total_seconds() / 60)
        return once * self.times

    usages: Mapped[list["JobUsage"]] = relationship(
        back_populates="job",
        order_by="JobUsage.id",
        cascade="all, delete-orphan",  # Un consumo no existe sin su trabajo.
    )


class JobUsage(Base):
    """Consumo de un filamento dentro de un trabajo: una fila por filamento."""

    __tablename__ = "job_usages"
    __table_args__ = (CheckConstraint("grams >= 0", name="grams_not_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("print_jobs.id"), index=True)
    # Lo que dice la impresora, por ejemplo «PLA negro». Ayuda a elegir la bobina.
    filament: Mapped[str]
    color_hex: Mapped[str | None]
    # Última bobina usada; vacío hasta confirmarla. Si hubo varias, lo que salió
    # de cada una está en stock_ledger.
    spool_id: Mapped[int | None] = mapped_column(ForeignKey("spools.id"))
    # Todo lo que sale de la bobina: pieza, purga y restos.
    grams: Mapped[Decimal] = mapped_column(TwoDecimals)

    job: Mapped[PrintJob] = relationship(back_populates="usages")

    @property
    def color_key(self) -> str:
        """El mismo que tienen las bobinas de ese material y color."""
        return color_key(self.filament)


class LedgerEntry(Base):
    """Movimiento de stock. Solo se añaden: no se modifican ni se borran."""

    __tablename__ = "stock_ledger"

    id: Mapped[int] = mapped_column(primary_key=True)
    spool_id: Mapped[int] = mapped_column(ForeignKey("spools.id"), index=True)
    # Vacío en el alta y en las correcciones, que no vienen de ningún trabajo.
    job_id: Mapped[int | None] = mapped_column(ForeignKey("print_jobs.id"), index=True)
    type: Mapped[LedgerType] = mapped_column(text_enum(LedgerType))
    # Negativo si sale filamento de la bobina y positivo si entra.
    delta_grams: Mapped[Decimal] = mapped_column(TwoDecimals)
    note: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=now)
