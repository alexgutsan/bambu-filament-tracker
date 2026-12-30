"""Rutas de las impresoras."""

from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.dependencies import SessionDep, Text
from app.db.models import Printer
from app.domain.consumption import NotFoundError, StockError
from app.language import t

router = APIRouter(prefix="/api/printers", tags=["Impresoras"])


class PrinterData(BaseModel):
    """Lo que envía la interfaz al crear o editar una impresora."""

    name: Text
    model: Text
    acquired_on: date


class PrinterRead(PrinterData):
    """Lo que devuelve el servidor."""

    # Permite crear este objeto a partir de una fila de la base de datos.
    model_config = ConfigDict(from_attributes=True)

    id: int
    # Las impresoras guardadas antes de pedir este dato no lo tienen.
    acquired_on: date | None


def check_date(data: PrinterData) -> None:
    if data.acquired_on > date.today():
        raise StockError(
            t(
                "El primer día con la impresora no puede ser futuro.",
                "Your first day with the printer cannot be in the future.",
            )
        )


@router.get("", response_model=list[PrinterRead])
def list_printers(session: SessionDep):
    return session.scalars(select(Printer).order_by(Printer.id)).all()


@router.post("", response_model=PrinterRead, status_code=201)
def create_printer(data: PrinterData, session: SessionDep):
    check_date(data)
    printer = Printer(**data.model_dump())
    session.add(printer)
    session.flush()  # Obtiene el id que asigna la base de datos.
    return printer


@router.put("/{printer_id}", response_model=PrinterRead)
def update_printer(printer_id: int, data: PrinterData, session: SessionDep):
    check_date(data)
    printer = session.get(Printer, printer_id)
    if printer is None:
        raise NotFoundError(
            t("Esta impresora no existe.", "This printer does not exist.")
        )
    printer.name = data.name
    printer.model = data.model
    printer.acquired_on = data.acquired_on
    return printer
