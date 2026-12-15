"""Leitura em streaming do CSV Principal de despesas dentro do ZIP do portal."""

import csv
import io
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

COLUNAS_PRINCIPAL: tuple[str, ...] = (
    "EXERCÍCIO",
    "CÓDIGO UG",
    "UG",
    "CNPJ CPF DO CREDOR",
    "CREDOR",
    "CÓDIGO FUNÇÃO",
    "FUNÇÃO",
    "EMPENHADO",
    "LIQUIDADO",
    "TOTAL PAGO",
)

_SEPARADOR = "\xa8"
_LIMITE_PULADAS = 0.001


class ErroDeFormato(Exception):
    """O arquivo da fonte não está no formato esperado."""


@dataclass
class Relatorio:
    lidas: int = 0
    puladas: int = 0


def linhas_principal(
    caminho_zip: Path, ano: int, relatorio: Relatorio | None = None
) -> Iterator[dict[str, str]]:
    """Devolve as linhas do CSV Principal do ano, só com `COLUNAS_PRINCIPAL`.

    Linhas com número de campos diferente do cabeçalho são puladas e contadas;
    se passarem de 0,1% do total, a leitura termina com `ErroDeFormato`.
    Esse erro de 0,1% só vem depois da última linha: consuma tudo antes de gravar.
    """
    relatorio = relatorio if relatorio is not None else Relatorio()
    nome = f"Despesa_{ano}/Despesa_Principal_{ano}.csv"
    try:
        with zipfile.ZipFile(caminho_zip) as zf:
            try:
                bruto = zf.open(nome)
            except KeyError:
                raise ErroDeFormato(f"Arquivo {nome} não encontrado no ZIP.") from None
            with bruto:
                texto = io.TextIOWrapper(bruto, encoding="latin-1", newline="")
                yield from _ler(csv.reader(texto, delimiter=_SEPARADOR), relatorio)
    except (zipfile.BadZipFile, zlib.error, EOFError):
        raise ErroDeFormato(
            f"O arquivo {caminho_zip} não é um ZIP válido ou está corrompido."
        ) from None


def _ler(leitor, relatorio: Relatorio) -> Iterator[dict[str, str]]:
    cabecalho = next(leitor, None) or []
    posicao = {nome: i for i, nome in enumerate(cabecalho)}
    faltando = [c for c in COLUNAS_PRINCIPAL if c not in posicao]
    if faltando:
        raise ErroDeFormato("Colunas ausentes no CSV: " + ", ".join(faltando) + ".")
    indices = [(c, posicao[c]) for c in COLUNAS_PRINCIPAL]
    total = 0
    for campos in leitor:
        if not campos:
            continue
        total += 1
        if len(campos) != len(cabecalho):
            relatorio.puladas += 1
            continue
        relatorio.lidas += 1
        yield {coluna: campos[i] for coluna, i in indices}
    if relatorio.puladas > total * _LIMITE_PULADAS:
        raise ErroDeFormato(
            f"Linhas puladas demais: {relatorio.puladas} de {total} (limite 0,1%)."
        )
