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
_SEPARADOR = " - "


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
        parte.upper() if parte.upper() in _SIGLAS else parte.capitalize()
        for parte in palavra.split("-")
    )


def limpar(texto: str) -> str:
    """Tira espaços extras e o ponto final; põe em caixa de título em português."""
    texto = " ".join(texto.split()).rstrip(".")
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
