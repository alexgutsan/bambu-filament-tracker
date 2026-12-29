"""Reglas de consumo de filamento.

Python puro: no conoce la base de datos, FastAPI ni la impresora.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


class StockError(ValueError):
    """Una operación de stock no cumple las reglas. El mensaje es para el usuario."""


class NotFoundError(StockError):
    """Se ha pedido algo que no existe."""


def to_grams(value: Decimal | int | float | str) -> Decimal:
    """Convierte un valor a gramos con dos decimales y rechaza los negativos.

    Usamos Decimal porque float comete pequeños errores: 0.1 + 0.2 no es 0.3.
    """
    try:
        # str() evita arrastrar el error interno de los float.
        grams = Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except InvalidOperation as error:
        raise StockError(f"«{value}» no es una cantidad de gramos válida.") from error

    if not grams.is_finite():
        raise StockError(f"«{value}» no es una cantidad de gramos válida.")
    if grams < 0:
        raise StockError("Los gramos no pueden ser negativos.")
    return grams


@dataclass(frozen=True)
class Consumption:
    """Gasto de un filamento en un trabajo, separado por motivo."""

    print_grams: Decimal
    purge_grams: Decimal
    waste_grams: Decimal

    def __post_init__(self) -> None:
        # Se ejecuta al crear el objeto, así que nunca existe un consumo inválido.
        # frozen=True impide asignar con normalidad; por eso object.__setattr__.
        for field in ("print_grams", "purge_grams", "waste_grams"):
            object.__setattr__(self, field, to_grams(getattr(self, field)))

    @property
    def total(self) -> Decimal:
        return self.print_grams + self.purge_grams + self.waste_grams

    def __str__(self) -> str:
        return (
            f"impresión {self.print_grams} g, "
            f"purga {self.purge_grams} g, "
            f"desecho {self.waste_grams} g"
        )
