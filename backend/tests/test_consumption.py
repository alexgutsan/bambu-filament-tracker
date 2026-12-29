"""Tests unitarios de las reglas: no necesitan base de datos."""

from decimal import Decimal

import pytest

from app.domain.consumption import Consumption, StockError, to_grams


def test_los_decimales_son_exactos():
    # Con float, 0.1 + 0.2 daría 0.30000000000000004.
    assert to_grams(0.1) + to_grams(0.2) == Decimal("0.30")


def test_redondea_a_dos_decimales():
    assert to_grams("12.345") == Decimal("12.35")


@pytest.mark.parametrize("value", [-1, "-0.01", "abc", "NaN", "Infinity"])
def test_rechaza_cantidades_no_validas(value):
    with pytest.raises(StockError):
        to_grams(value)


def test_rechaza_un_consumo_negativo():
    with pytest.raises(StockError):
        Consumption("PLA Negro", -1)
