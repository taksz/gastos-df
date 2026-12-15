"""Padronização de nomes de órgãos e credores."""

import re
import unicodedata

_CONECTORES = {
    "de", "da", "do", "das", "dos", "e", "a", "à", "às", "ao", "aos", "o",
    "em", "na", "no", "nas", "nos", "para", "com", "por",
}  # fmt: skip
_SIGLAS = {
    "DF", "GDF", "SES", "SEEDF", "PMDF", "CBMDF", "PCDF", "IPREV", "NOVACAP",
    "DER", "DETRAN", "CEB", "CAESB", "BRB", "FAP", "TCDF", "CLDF", "SLU",
    "METRÔ", "INAS", "TERRACAP", "SA", "LTDA", "ME", "EPP", "EIRELI",
}  # fmt: skip
# formas societárias que costumam vir com ponto final, que é mantido (LTDA.)
_FORMAS_SOCIETARIAS = {"SA", "LTDA", "ME", "EPP", "EIRELI"}
_SEPARADOR = " - "
# letras isoladas unidas por ".", "/" ou "&", com ponto final opcional: S.A., S/A, G&E, S.A
_ABREVIACAO = re.compile(r"[^\W\d_](?:[./&][^\W\d_])+\.?")


def _eh_sigla_final(trecho: str) -> bool:
    letras = [c for c in trecho if c != "/"]
    return (
        bool(letras)
        and 1 <= len(letras) <= 10
        and all(c.isalpha() or c == "/" for c in trecho)
    )


def _palavra(palavra: str, primeira: bool) -> str:
    if not primeira and palavra.lower() in _CONECTORES:
        return palavra.lower()
    return "-".join(
        parte.upper() if _eh_sigla(parte) else parte.capitalize() for parte in palavra.split("-")
    )


def _eh_sigla(parte: str) -> bool:
    return parte.rstrip(".").upper() in _SIGLAS or bool(_ABREVIACAO.fullmatch(parte))


def _sem_ponto_final(texto: str) -> str:
    """Tira o ponto final, menos depois de forma societária ou abreviação (LTDA., S.A.)."""
    ultima = texto.rpartition(" ")[2].rpartition("-")[2]
    if ultima.endswith(".") and (
        ultima.rstrip(".").upper() in _FORMAS_SOCIETARIAS or _ABREVIACAO.fullmatch(ultima)
    ):
        return texto
    return texto.rstrip(".")


def limpar(texto: str) -> str:
    """Tira espaços extras e o ponto final; põe em caixa de título em português.

    Siglas conhecidas e abreviações de letras (S.A., S/A, G&E) ficam em maiúsculas.
    """
    texto = _sem_ponto_final(" ".join(texto.split()))
    sigla_final = ""
    if _SEPARADOR in texto:
        texto, _, ultimo = texto.rpartition(_SEPARADOR)
        if _eh_sigla_final(ultimo):
            sigla_final = ultimo.upper()
        else:
            texto = texto + _SEPARADOR + ultimo
    palavras = [_palavra(p, i == 0) for i, p in enumerate(texto.split(" "))]
    resultado = " ".join(palavras)
    if sigla_final:
        resultado += _SEPARADOR + sigla_final
    return resultado


def chave_busca(texto: str) -> str:
    """Minúsculas, sem acento, espaços colapsados."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return " ".join(sem_acento.lower().split())
