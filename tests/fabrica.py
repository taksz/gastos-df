"""Gera ZIPs de teste no formato real do portal (CSV latin-1, separador 0xA8)."""

import zipfile
from pathlib import Path

SEPARADOR = "\xa8"

CABECALHO_PRINCIPAL = [
    "EXERCÍCIO",
    "CÓDIGO UG",
    "UG",
    "CÓDIGO GESTÃO",
    "GESTÃO",
    "CNPJ CPF DO CREDOR",
    "CREDOR",
    "PROCESSO",
    "CÓDIGO FONTE DE RECURSOS",
    "FONTE DE RECURSOS",
    "CÓDIGO ESFERA",
    "ESFERA",
    "CÓDIGO FUNÇÃO",
    "FUNÇÃO",
    "CÓDIGO SUBFUNÇÃO",
    "SUBFUNÇÃO",
    "CÓDIGO PROGRAMA",
    "PROGRAMA",
    "CÓDIGO AÇÃO",
    "AÇÃO",
    "CÓDIGO SUBTÍTULO",
    "SUBTÍTULO",
    "CÓDIGO CATEGORIA ECONÔMICA",
    "CATEGORIA ECONÔMICA",
    "CÓDIGO MODALIDADE DE APLICAÇÃO",
    "MODALIDADE DE APLICAÇÃO",
    "CÓDIGO GRUPO DE NATUREZA DESPESA",
    "GRUPO DE NATUREZA DESPESA",
    "CÓDIGO ELEMENTO DESPESA",
    "ELEMENTO DESPESA",
    "CÓDIGO PROGRAMA DE TRABALHO",
    "PROGRAMA DE TRABALHO",
    "CÓDIGO TIPO DESPESA",
    "TIPO DESPESA",
    "EMPENHADO",
    "LIQUIDADO",
    "PAGO EX",
    "PAGO RPP",
    "PAGO RPNP",
    "PAGO RET",
    "TOTAL PAGO",
]


def _linha(valores: list[str]) -> str:
    return SEPARADOR.join(f'"{v}"' for v in valores)


def criar_zip(
    pasta: Path,
    ano: int,
    linhas: list[dict],
    cabecalho: list[str] | None = None,
    linhas_cruas: list[str] = (),
) -> Path:
    """Grava `Despesa_{ano}.zip` em `pasta` com o CSV Principal e devolve o caminho."""
    cabecalho = CABECALHO_PRINCIPAL if cabecalho is None else cabecalho
    texto = [_linha(cabecalho)]
    for linha in linhas:
        texto.append(_linha([str(linha.get(coluna, "")) for coluna in cabecalho]))
    texto.extend(linhas_cruas)
    conteudo = ("\r\n".join(texto) + "\r\n").encode("latin-1")
    caminho = Path(pasta) / f"Despesa_{ano}.zip"
    with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"Despesa_{ano}/Despesa_Principal_{ano}.csv", conteudo)
    return caminho
