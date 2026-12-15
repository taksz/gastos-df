import pytest
import requests

import fonte
from fonte import ErroDeFonte, Recurso, baixar, listar_recursos


class Resposta:
    def __init__(self, status=200, json_=None, blocos=(b"",)):
        self.status_code = status
        self._json = json_
        self._blocos = blocos

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}", response=self)

    def json(self):
        return self._json

    def iter_content(self, chunk_size):
        yield from self._blocos

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Sessao:
    def __init__(self, *respostas):
        self.respostas = list(respostas)
        self.chamadas = []

    def get(self, url, **kw):
        self.chamadas.append((url, kw))
        r = self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _recurso(nome, data, url="/o/dados-abertos/x.zip"):
    return {"name": nome, "lastModified": data, "downloadUrl": url}


def test_lista_anos_e_ignora_dicionario_e_anos_antigos():
    corpo = {
        "resourceDetails": [
            _recurso("Despesa 2026", "2026-11-27T18:32:33Z", "/o/a/2026.zip"),
            _recurso("Despesa 2019", "2020-02-01T00:00:00Z", "/o/a/2019.zip"),
            _recurso("Despesa 2018", "2019-02-01T00:00:00Z"),
            _recurso("Dicionário de Dados 2024", "2024-01-01T00:00:00Z"),
            _recurso("Leia-me", "2024-01-01T00:00:00Z"),
        ]
    }
    sessao = Sessao(Resposta(json_=corpo))
    r = listar_recursos(sessao)
    assert sorted(r) == [2019, 2026]
    assert r[2026] == Recurso(2026, "https://dados.df.gov.br/o/a/2026.zip", "2026-11-27")
    url, kw = sessao.chamadas[0]
    assert url == fonte.URL_CONJUNTO
    assert kw["headers"]["User-Agent"] == fonte.USER_AGENT
    assert kw["timeout"] == (10, 60)


def test_dois_recursos_do_mesmo_ano_fica_o_mais_recente():
    corpo = {
        "resourceDetails": [
            _recurso("Despesa 2025 (a)", "2025-05-01T00:00:00Z", "/a.zip"),
            _recurso("Despesa 2025 (b)", "2025-09-01T00:00:00Z", "/b.zip"),
            _recurso("Despesa 2025 (c)", "2025-06-01T00:00:00Z", "/c.zip"),
        ]
    }
    r = listar_recursos(Sessao(Resposta(json_=corpo)))
    assert r[2025].url.endswith("/b.zip")


def test_url_absoluta_e_mantida():
    corpo = {"resourceDetails": [_recurso("Despesa 2024", "2024-01-02T00:00:00Z", "https://x.org/a.zip")]}
    assert listar_recursos(Sessao(Resposta(json_=corpo)))[2024].url == "https://x.org/a.zip"


def test_resposta_sem_resource_details():
    with pytest.raises(ErroDeFonte):
        listar_recursos(Sessao(Resposta(json_={"outra": 1})))


def test_baixa_em_blocos(tmp_path):
    sessao = Sessao(Resposta(blocos=(b"ab", b"cd")))
    destino = tmp_path / "x.zip"
    assert baixar(sessao, "https://x/y.zip", destino) == destino
    assert destino.read_bytes() == b"abcd"
    kw = sessao.chamadas[0][1]
    assert kw["stream"] is True
    assert kw["timeout"] == (10, 120)
    assert kw["headers"]["User-Agent"] == fonte.USER_AGENT


def test_tenta_de_novo_apos_503(tmp_path):
    sessao = Sessao(Resposta(status=503), Resposta(blocos=(b"ok",)))
    esperas = []
    baixar(sessao, "https://x/y.zip", tmp_path / "x.zip", dormir=esperas.append)
    assert len(sessao.chamadas) == 2
    assert esperas == [10]
    assert (tmp_path / "x.zip").read_bytes() == b"ok"


def test_tenta_de_novo_apos_erro_de_rede(tmp_path):
    sessao = Sessao(requests.ConnectionError("caiu"), Resposta(blocos=(b"ok",)))
    baixar(sessao, "https://x/y.zip", tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 2


def test_desiste_apos_duas_falhas_de_rede(tmp_path):
    sessao = Sessao(Resposta(status=500), Resposta(status=502))
    with pytest.raises(ErroDeFonte):
        baixar(sessao, "https://x/y.zip", tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 2


def test_404_desiste_direto(tmp_path):
    sessao = Sessao(Resposta(status=404))
    with pytest.raises(ErroDeFonte):
        baixar(sessao, "https://x/y.zip", tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 1
