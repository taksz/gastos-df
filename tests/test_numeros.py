from decimal import Decimal

import pytest

from numeros import reais, valor_br


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("11204,33", Decimal("11204.33")),
        (",00", Decimal("0")),
        ("", Decimal("0")),
        ("1.234,56", Decimal("1234.56")),
        ("-5,10", Decimal("-5.10")),
    ],
)
def test_valor_br(texto, esperado):
    assert valor_br(texto) == esperado


@pytest.mark.parametrize("texto", ["abc", "1,2,3", "12x,00"])
def test_valor_br_invalido(texto):
    with pytest.raises(ValueError):
        valor_br(texto)


def test_reais_arredonda_meio_para_cima():
    assert reais(Decimal("2.675")) == 2.68
    assert reais(Decimal("0.005")) == 0.01


def test_reais_devolve_float():
    assert isinstance(reais(Decimal("10")), float)
    assert reais(Decimal("1234.5")) == 1234.5
