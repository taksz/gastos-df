"""Acesso ao portal de dados abertos do DF: lista os arquivos anuais e baixa os ZIPs."""

import re
import time
from dataclasses import dataclass
from pathlib import Path

import requests

URL_CONJUNTO = (
    "https://dados.df.gov.br/o/dados-abertos/v1.0/datasets/"
    "portal-da-transparencia-despesas-da-administracao-publica-do-distrito-federal"
)
URL_BASE = "https://dados.df.gov.br"
USER_AGENT = "gastos-df/1.0 (+https://github.com/taksz/gastos-df)"
ANO_INICIAL = 2019

_BLOCO = 1024 * 1024
_ESPERA_NOVA_TENTATIVA = 10
_ANO = re.compile(r"\b(20\d\d)\b")


class ErroDeFonte(Exception):
    """A fonte está fora do ar ou respondeu algo inesperado."""


@dataclass
class Recurso:
    ano: int
    url: str
    atualizado_em: str


def _absoluta(url: str) -> str:
    return url if url.startswith("http") else URL_BASE + "/" + url.lstrip("/")


def listar_recursos(sessao) -> dict[int, Recurso]:
    """Lista os arquivos anuais (ano -> Recurso), do mais recente em caso de repetição."""
    resposta = sessao.get(
        URL_CONJUNTO, headers={"User-Agent": USER_AGENT}, timeout=(10, 60)
    )
    resposta.raise_for_status()
    detalhes = resposta.json().get("resourceDetails")
    if not isinstance(detalhes, list):
        raise ErroDeFonte("A resposta da fonte não traz a lista de arquivos (resourceDetails).")
    recursos: dict[int, Recurso] = {}
    for item in detalhes:
        nome = item.get("name") or ""
        achado = _ANO.search(nome)
        if "dicion" in nome.lower() or not achado:
            continue
        ano = int(achado.group(1))
        url = item.get("downloadUrl")
        if ano < ANO_INICIAL or not url:
            continue
        recurso = Recurso(ano, _absoluta(url), (item.get("lastModified") or "")[:10])
        atual = recursos.get(ano)
        if atual is None or recurso.atualizado_em > atual.atualizado_em:
            recursos[ano] = recurso
    return recursos


def baixar(sessao, url: str, destino: Path, dormir=time.sleep) -> Path:
    """Baixa `url` para `destino` em blocos; uma nova tentativa após 10 s em erro de rede ou 5xx."""
    destino = Path(destino)
    ultimo_erro = None
    for tentativa in range(2):
        if tentativa:
            dormir(_ESPERA_NOVA_TENTATIVA)
        try:
            with sessao.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=(10, 120), stream=True
            ) as resposta:
                if 400 <= resposta.status_code < 500:
                    raise ErroDeFonte(f"A fonte recusou o download (HTTP {resposta.status_code}).")
                resposta.raise_for_status()
                with open(destino, "wb") as arquivo:
                    for bloco in resposta.iter_content(_BLOCO):
                        arquivo.write(bloco)
            return destino
        except requests.RequestException as erro:
            ultimo_erro = erro
    raise ErroDeFonte(f"Falha ao baixar o arquivo após duas tentativas: {ultimo_erro}")
