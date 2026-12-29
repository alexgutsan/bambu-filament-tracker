"""Tipos de columna propios: traducen entre Python y lo que SQLite sabe guardar."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import DateTime, Integer
from sqlalchemy.types import TypeDecorator


class TwoDecimals(TypeDecorator):
    """Decimal en Python, número entero de centésimas en SQLite.

    SQLite no tiene decimales exactos: 12.34 se guarda como 1234.
    """

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        """De Python a la base de datos."""
        if value is None:
            return None
        hundredths = Decimal(value) * 100
        if hundredths != int(hundredths):
            raise ValueError(f"{value} tiene más de dos decimales")
        return int(hundredths)

    def process_result_value(self, value, dialect):
        """De la base de datos a Python."""
        return (
            None if value is None else (Decimal(value) / 100).quantize(Decimal("0.01"))
        )


class UtcDateTime(TypeDecorator):
    """Fecha y hora siempre en UTC, porque SQLite no guarda la zona horaria."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("La fecha debe indicar su zona horaria")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect):
        return None if value is None else value.replace(tzinfo=UTC)
