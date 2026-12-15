"""Agregação das linhas de um ano por área, órgão e credor."""

import re
from collections import defaultdict
from collections.abc import Iterable
from decimal import Decimal

from nomes import limpar
from numeros import reais, valor_br

GRUPOS: tuple[tuple[str, str], ...] = (
    ("folha", "Folha de pagamento e programas"),
    ("repasses", "Repasses entre órgãos do GDF"),
    ("pessoas", "Pessoas físicas"),
)
_FOLHA = re.compile(r"\d{2}[A-Z]{2}\d{7}")
_REPASSES = re.compile(r"\d{6}-\d{5}")
CORTE_BUSCA = Decimal("250000")
# 5+ dígitos seguidos (com "." ou "-" no meio): CPF, inclusive truncado pelos 50 caracteres da fonte
_DIGITOS_NO_NOME = re.compile(r"(?:\d[.\-]?){4}\d")
TOP_CREDORES = 100
_PESOS_CNPJ = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
ORGAOS_POR_AREA = 5


def _cnpj_valido(documento: str) -> bool:
    """Confere os dois dígitos verificadores de um CNPJ de 14 dígitos."""

    def digito(base: str) -> str:
        pesos = _PESOS_CNPJ[-len(base):]
        resto = sum(int(c) * p for c, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    return digito(documento[:12]) == documento[12] and digito(documento[:13]) == documento[13]


def _eh_pj(documento: str, nome: str = "") -> bool:
    """Empresa: 14 dígitos no documento e nenhuma sequência de 5+ dígitos no nome (MEI com CPF).

    Um documento que começa com "000" pode ser um CPF completado com zeros à esquerda; ele só
    conta como empresa se os dígitos verificadores forem de um CNPJ válido (como os do Banco do
    Brasil e do BRB, que começam com "00000").
    """
    return (
        len(documento) == 14
        and documento.isascii()
        and documento.isdigit()
        and (not documento.startswith("000") or _cnpj_valido(documento))
        and not _DIGITOS_NO_NOME.search(nome)
    )


def _grupo(documento: str, nome: str) -> str | None:
    """None se for empresa; senão o grupo ("folha", "repasses" ou "pessoas")."""
    if _eh_pj(documento, nome):
        return None
    if _FOLHA.fullmatch(documento):
        return "folha"
    if _REPASSES.fullmatch(documento):
        return "repasses"
    return "pessoas"


def _ordenar(itens: dict[str, list]) -> list[tuple[str, Decimal]]:
    """Recebe {codigo: [nome, pago]} e ordena por pago desc, depois nome."""
    return sorted(((n, p) for n, p in itens.values()), key=lambda x: (-x[1], x[0]))


def _lista(pares: Iterable[tuple[str, Decimal]]) -> list[dict]:
    return [{"nome": n, "pago": reais(p)} for n, p in pares]


def agregar_ano(linhas: Iterable[dict[str, str]], ano: int) -> dict:
    zero = Decimal(0)
    emp = liq = pago_total = zero
    agrupado = {codigo: zero for codigo, _ in GRUPOS}
    areas: dict[str, list] = {}
    orgaos: dict[str, list] = {}
    credores: dict[str, list] = {}
    area_orgaos: dict[str, dict[str, list]] = defaultdict(dict)

    for l in linhas:
        e = valor_br(l["EMPENHADO"])
        q = valor_br(l["LIQUIDADO"])
        p = valor_br(l["TOTAL PAGO"])
        emp += e
        liq += q
        pago_total += p

        cod_ug, cod_fn = l["CÓDIGO UG"], l["CÓDIGO FUNÇÃO"]
        nome_ug = limpar(l["UG"])
        orgaos.setdefault(cod_ug, [nome_ug, zero])
        orgaos[cod_ug][1] += p
        areas.setdefault(cod_fn, [limpar(l["FUNÇÃO"]), zero])
        areas[cod_fn][1] += p
        dentro = area_orgaos[cod_fn].setdefault(cod_ug, [orgaos[cod_ug][0], zero])
        dentro[1] += p

        doc = l["CNPJ CPF DO CREDOR"]
        grupo = _grupo(doc, l["CREDOR"])
        if grupo is None:
            credores.setdefault(doc, [limpar(l["CREDOR"]), zero])
            credores[doc][1] += p
        else:
            agrupado[grupo] += p

    lista_areas = []
    for cod, (nome, pago) in areas.items():
        if pago == 0:
            continue
        top = [(n, v) for n, v in _ordenar(area_orgaos[cod]) if v > 0][:ORGAOS_POR_AREA]
        lista_areas.append((nome, pago, _lista(top)))
    lista_areas.sort(key=lambda a: (-a[1], a[0]))

    orgaos_ord = [(n, p) for n, p in _ordenar(orgaos) if p != 0]
    credores_ord = [(n, p) for n, p in _ordenar(credores) if p > 0]

    busca = [(n, "orgao", p) for n, p in orgaos_ord]
    busca += [(n, "credor", p) for n, p in credores_ord if p >= CORTE_BUSCA]
    busca.sort(key=lambda b: (-b[2], b[0]))

    return {
        "ano": ano,
        "totais": {
            "empenhado": reais(emp),
            "liquidado": reais(liq),
            "pago": reais(pago_total),
        },
        "areas": [{"nome": n, "pago": reais(p), "orgaos": o} for n, p, o in lista_areas],
        "orgaos": _lista(orgaos_ord),
        "credores_top": _lista(credores_ord[:TOP_CREDORES]),
        "agrupados": [
            {"grupo": codigo, "nome": nome, "pago": reais(agrupado[codigo])}
            for codigo, nome in GRUPOS
        ],
        "busca": [
            {"nome": n, "tipo": t, "pago": reais(p)}
            for n, t, p in busca
        ],
    }
