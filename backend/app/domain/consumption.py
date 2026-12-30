"""Reglas de consumo de filamento.

Python puro: no conoce la base de datos, FastAPI ni la impresora.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from app.language import t


class StockError(ValueError):
    """Una operación de stock no cumple las reglas. El mensaje es para el usuario."""


class NotFoundError(StockError):
    """Se ha pedido algo que no existe."""


class MissingGramsError(StockError):
    """Las bobinas elegidas no tienen gramos suficientes para un consumo."""

    def __init__(self, message: str, usage_id: int) -> None:
        super().__init__(message)
        # La interfaz lo usa para saber en qué filamento pedir otra bobina.
        self.usage_id = usage_id


def to_grams(value: Decimal | int | float | str) -> Decimal:
    """Convierte un valor a gramos con dos decimales y rechaza los negativos.

    Usamos Decimal porque float comete pequeños errores: 0.1 + 0.2 no es 0.3.
    """
    try:
        # str() evita arrastrar el error interno de los float.
        grams = Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP)
    except InvalidOperation as error:
        raise StockError(_not_grams(value)) from error

    if not grams.is_finite():
        raise StockError(_not_grams(value))
    if grams < 0:
        raise StockError(
            t("Los gramos no pueden ser negativos.", "Grams cannot be negative.")
        )
    return grams


def _not_grams(value: object) -> str:
    return t(
        f"«{value}» no es una cantidad de gramos válida.",
        f"“{value}” is not a valid amount of grams.",
    )


def show_grams(grams: Decimal) -> str:
    """Texto para los mensajes: «24,65 g», o «24.65 g» en inglés."""
    return f"{grams:.2f} g".replace(".", t(",", "."))


@dataclass(frozen=True)
class Consumption:
    """Gramos de un filamento que gasta un trabajo, con todo incluido."""

    filament: str  # Por ejemplo «PLA Negro».
    grams: Decimal
    color_hex: str | None = None  # Por ejemplo «#1a1a1a», si se conoce.

    def __post_init__(self) -> None:
        # Se ejecuta al crear el objeto, así que nunca existe un consumo inválido.
        # frozen=True impide asignar con normalidad; por eso object.__setattr__.
        object.__setattr__(self, "grams", to_grams(self.grams))
