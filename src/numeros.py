"""Conversões de números no formato brasileiro."""

import re
from decimal import ROUND_HALF_UP, Decimal

_PADRAO = re.compile(r"-?(\d+|\d{1,3}(\.\d{3})+)?(,\d*)?")


def valor_br(texto: str) -> Decimal:
    """Converte "1.234,56" em Decimal. Vazio vale zero; texto inválido dá ValueError."""
    texto = texto.strip()
    if texto == "":
        return Decimal("0")
    if not _PADRAO.fullmatch(texto) or not any(c.isdigit() for c in texto):
        raise ValueError(f"valor inválido: {texto!r}")
    return Decimal(texto.replace(".", "").replace(",", "."))


def reais(v: Decimal) -> float:
    """Arredonda para 2 casas (meio para cima) e devolve float para o JSON."""
    return float(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
