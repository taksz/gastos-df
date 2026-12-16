"""Acesso ao portal de dados abertos do DF: lista os arquivos anuais e baixa os ZIPs."""

import re
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests

URL_CONJUNTO = (
    "https://dados.df.gov.br/o/dados-abertos/v1.0/datasets/"
    "portal-da-transparencia-despesas-da-administracao-publica-do-distrito-federal"
)
URL_BASE = "https://dados.df.gov.br"
HOST_PERMITIDO = "dados.df.gov.br"
LIMITE_BYTES = 500 * 1024 * 1024
USER_AGENT = "gastos-df/1.0 (+https://github.com/taksz/gastos-df)"
ANO_INICIAL = 2019

_BLOCO = 1024 * 1024
_ESPERA_NOVA_TENTATIVA = 10
_ESPERAS_LISTAGEM = (10, 30)
_ANO = re.compile(r"\b(20\d\d)\b")


class ErroDeFonte(Exception):
    """A fonte está fora do ar ou respondeu algo inesperado."""


@dataclass
class Recurso:
    ano: int
    url: str
    atualizado_em: str


def _absoluta(url: str) -> str:
    return urljoin(URL_BASE + "/", url)


def _conferir_endereco(url: str) -> None:
    """Só aceita download por https do próprio portal de dados abertos do DF."""
    partes = urlsplit(url)
    if partes.scheme != "https" or partes.hostname != HOST_PERMITIDO:
        raise ErroDeFonte(
            f"Endereço de download fora do portal ({partes.scheme}://{partes.hostname}); "
            f"só é aceito https://{HOST_PERMITIDO}."
        )


def _tamanho(n: int) -> str:
    mb = n // (1024 * 1024)
    return f"{mb} MB" if mb else f"{n} bytes"


def _gravar(resposta, destino: Path, limite_bytes: int) -> None:
    """Grava o corpo em blocos; apaga o arquivo parcial se passar do limite ou der erro."""
    total = 0
    try:
        with open(destino, "wb") as arquivo:
            for bloco in resposta.iter_content(_BLOCO):
                total += len(bloco)
                if total > limite_bytes:
                    raise ErroDeFonte(
                        f"O arquivo passou de {_tamanho(limite_bytes)}; download interrompido."
                    )
                arquivo.write(bloco)
    except BaseException:
        destino.unlink(missing_ok=True)
        raise


def _pedir_listagem(sessao, dormir):
    """GET da listagem com até três tentativas (esperas de 10 s e 30 s) em erro de rede ou 5xx."""
    ultimo_erro = None
    for tentativa, espera in enumerate((0, *_ESPERAS_LISTAGEM)):
        if tentativa:
            dormir(espera)
        try:
            resposta = sessao.get(
                URL_CONJUNTO, headers={"User-Agent": USER_AGENT}, timeout=(30, 60)
            )
        except requests.RequestException as erro:
            ultimo_erro = erro
            continue
        if 400 <= resposta.status_code < 500:
            raise ErroDeFonte(f"A fonte recusou a listagem (HTTP {resposta.status_code}).")
        if resposta.status_code >= 500:
            ultimo_erro = f"HTTP {resposta.status_code}"
            continue
        return resposta
    raise ErroDeFonte(f"A fonte não respondeu à listagem após três tentativas: {ultimo_erro}")


def listar_recursos(sessao, dormir=None) -> dict[int, Recurso]:
    """Lista os arquivos anuais (ano -> Recurso), do mais recente em caso de repetição."""
    resposta = _pedir_listagem(sessao, dormir or time.sleep)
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


def baixar(
    sessao, url: str, destino: Path, dormir=time.sleep, limite_bytes: int = LIMITE_BYTES
) -> Path:
    """Baixa `url` para `destino` em blocos; uma nova tentativa após 10 s em erro de rede ou 5xx.

    Só baixa de https://dados.df.gov.br, não segue redirecionamentos e desiste se o arquivo
    passar de `limite_bytes`.
    """
    destino = Path(destino)
    _conferir_endereco(url)
    ultimo_erro = None
    for tentativa in range(2):
        if tentativa:
            dormir(_ESPERA_NOVA_TENTATIVA)
        try:
            with sessao.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=(30, 120),
                stream=True,
                allow_redirects=False,
            ) as resposta:
                if 300 <= resposta.status_code < 400:
                    raise ErroDeFonte(
                        f"A fonte redirecionou o download (HTTP {resposta.status_code}); "
                        "redirecionamentos não são seguidos."
                    )
                if 400 <= resposta.status_code < 500:
                    raise ErroDeFonte(f"A fonte recusou o download (HTTP {resposta.status_code}).")
                resposta.raise_for_status()
                _gravar(resposta, destino, limite_bytes)
            return destino
        except requests.RequestException as erro:
            ultimo_erro = erro
    raise ErroDeFonte(f"Falha ao baixar o arquivo após duas tentativas: {ultimo_erro}")
