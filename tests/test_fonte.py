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


URL = "https://dados.df.gov.br/o/dados-abertos/y.zip"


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
    assert kw["timeout"] == (30, 60)


def _corpo_2024():
    return {"resourceDetails": [_recurso("Despesa 2024", "2024-01-02T00:00:00Z", "/a.zip")]}


def test_listagem_tenta_de_novo_apos_tempo_esgotado():
    sessao = Sessao(requests.ReadTimeout("lento"), Resposta(json_=_corpo_2024()))
    esperas = []
    assert sorted(listar_recursos(sessao, dormir=esperas.append)) == [2024]
    assert len(sessao.chamadas) == 2
    assert esperas == [10]


def test_listagem_tenta_de_novo_apos_5xx():
    sessao = Sessao(Resposta(status=503), Resposta(status=502), Resposta(json_=_corpo_2024()))
    esperas = []
    assert sorted(listar_recursos(sessao, dormir=esperas.append)) == [2024]
    assert esperas == [10, 30]


def test_listagem_desiste_apos_tres_falhas():
    sessao = Sessao(
        requests.ConnectTimeout("a"), requests.ConnectionError("b"), requests.ReadTimeout("c")
    )
    esperas = []
    with pytest.raises(ErroDeFonte, match="três tentativas"):
        listar_recursos(sessao, dormir=esperas.append)
    assert len(sessao.chamadas) == 3
    assert esperas == [10, 30]


def test_listagem_4xx_desiste_direto():
    sessao = Sessao(Resposta(status=404))
    esperas = []
    with pytest.raises(ErroDeFonte):
        listar_recursos(sessao, dormir=esperas.append)
    assert len(sessao.chamadas) == 1
    assert esperas == []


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
    assert baixar(sessao, URL, destino) == destino
    assert destino.read_bytes() == b"abcd"
    kw = sessao.chamadas[0][1]
    assert kw["stream"] is True
    assert kw["timeout"] == (30, 120)
    assert kw["headers"]["User-Agent"] == fonte.USER_AGENT
    assert kw["allow_redirects"] is False


def test_tenta_de_novo_apos_503(tmp_path):
    sessao = Sessao(Resposta(status=503), Resposta(blocos=(b"ok",)))
    esperas = []
    baixar(sessao, URL, tmp_path / "x.zip", dormir=esperas.append)
    assert len(sessao.chamadas) == 2
    assert esperas == [10]
    assert (tmp_path / "x.zip").read_bytes() == b"ok"


def test_tenta_de_novo_apos_erro_de_rede(tmp_path):
    sessao = Sessao(requests.ConnectionError("caiu"), Resposta(blocos=(b"ok",)))
    baixar(sessao, URL, tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 2


def test_desiste_apos_duas_falhas_de_rede(tmp_path):
    sessao = Sessao(Resposta(status=500), Resposta(status=502))
    with pytest.raises(ErroDeFonte):
        baixar(sessao, URL, tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 2


def test_404_desiste_direto(tmp_path):
    sessao = Sessao(Resposta(status=404))
    with pytest.raises(ErroDeFonte):
        baixar(sessao, URL, tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 1


def test_url_relativa_sem_barra_vira_absoluta_no_portal():
    corpo = {"resourceDetails": [_recurso("Despesa 2024", "2024-01-02T00:00:00Z", "o/a/2024.zip")]}
    url = listar_recursos(Sessao(Resposta(json_=corpo)))[2024].url
    assert url == "https://dados.df.gov.br/o/a/2024.zip"


@pytest.mark.parametrize(
    "url",
    [
        "http://dados.df.gov.br/o/a.zip",
        "https://x.org/a.zip",
        "https://dados.df.gov.br.exemplo.org/a.zip",
        "https://outro.dados.df.gov.br/a.zip",
        "https://usuario@exemplo.org/dados.df.gov.br/a.zip",
        "//exemplo.org/a.zip",
    ],
)
def test_so_baixa_por_https_do_portal(tmp_path, url):
    sessao = Sessao(Resposta(blocos=(b"x",)))
    with pytest.raises(ErroDeFonte, match="dados.df.gov.br"):
        baixar(sessao, fonte._absoluta(url), tmp_path / "x.zip", dormir=lambda s: None)
    assert sessao.chamadas == []
    assert not (tmp_path / "x.zip").exists()


@pytest.mark.parametrize("status", [301, 302, 307])
def test_redirecionamento_nao_e_seguido(tmp_path, status):
    sessao = Sessao(Resposta(status=status, blocos=(b"x",)))
    with pytest.raises(ErroDeFonte, match="redirecion"):
        baixar(sessao, URL, tmp_path / "x.zip", dormir=lambda s: None)
    assert len(sessao.chamadas) == 1
    assert not (tmp_path / "x.zip").exists()


def test_desiste_e_apaga_o_parcial_se_passar_do_limite(tmp_path):
    sessao = Sessao(Resposta(blocos=(b"abcd", b"efgh", b"ijkl")))
    destino = tmp_path / "x.zip"
    with pytest.raises(ErroDeFonte, match="10 bytes"):
        baixar(sessao, URL, destino, dormir=lambda s: None, limite_bytes=10)
    assert len(sessao.chamadas) == 1
    assert not destino.exists()


def test_arquivo_exatamente_no_limite_passa(tmp_path):
    destino = tmp_path / "x.zip"
    baixar(Sessao(Resposta(blocos=(b"abcd", b"efgh"))), URL, destino, limite_bytes=8)
    assert destino.read_bytes() == b"abcdefgh"


def test_limite_padrao_de_500_mb():
    assert fonte.LIMITE_BYTES == 500 * 1024 * 1024
    assert fonte._tamanho(fonte.LIMITE_BYTES) == "500 MB"


def test_erro_de_rede_no_meio_apaga_o_parcial_e_tenta_de_novo(tmp_path):
    class Cai(Resposta):
        def iter_content(self, chunk_size):
            yield b"ab"
            raise requests.ConnectionError("caiu no meio")

    destino = tmp_path / "x.zip"
    with pytest.raises(ErroDeFonte):
        baixar(Sessao(Cai(), Cai()), URL, destino, dormir=lambda s: None)
    assert not destino.exists()
