import json
from datetime import datetime, timedelta, timezone

import pytest

import cli
import fonte
from fabrica import criar_zip

AGORA = datetime(2026, 12, 15, 9, 0, tzinfo=timezone(timedelta(hours=-3)))
NOME_PF = "FULANA INVENTADA DA SILVA"


def _linha(ug="1", doc="12345678000190", credor="EMPRESA UM LTDA", pago="100,00", ano="2025"):
    return {
        "EXERCÍCIO": ano, "CÓDIGO UG": ug, "UG": f"ORGAO {ug}",
        "CNPJ CPF DO CREDOR": doc, "CREDOR": credor,
        "CÓDIGO FUNÇÃO": "12", "FUNÇÃO": "EDUCAÇÃO.",
        "EMPENHADO": "500,00", "LIQUIDADO": "300,00", "TOTAL PAGO": pago,
    }


def _linhas():
    return [_linha(), _linha(doc="***123456**", credor=NOME_PF, pago="50,00")]


class Resposta:
    def __init__(self, json_=None, corpo=b""):
        self.status_code = 200
        self._json, self._corpo = json_, corpo

    def raise_for_status(self):
        pass

    def json(self):
        return self._json

    def iter_content(self, n):
        yield self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Sessao:
    """Serve a listagem e um ZIP por ano; conta as chamadas."""

    def __init__(self, tmp_path, datas, quebrar=(), sem_lista=False):
        self.datas = dict(datas)
        self.zips = {}
        for ano in self.datas:
            pasta = tmp_path / f"fonte{ano}"
            pasta.mkdir(exist_ok=True)
            z = criar_zip(pasta, ano, _linhas())
            self.zips[ano] = b"isto nao e um zip" if ano in quebrar else z.read_bytes()
        self.sem_lista = sem_lista
        self.listagens = 0
        self.downloads = []

    def get(self, url, **kw):
        if url == fonte.URL_CONJUNTO:
            self.listagens += 1
            if self.sem_lista:
                raise cli.requests.ConnectionError("fora do ar")
            return Resposta(json_={"resourceDetails": [
                {"name": f"Despesa {a}", "lastModified": f"{d}T10:00:00Z",
                 "downloadUrl": f"/o/dados-abertos/{a}.zip"}
                for a, d in self.datas.items()
            ]})
        ano = int(url.rsplit("/", 1)[1][:4])
        self.downloads.append(ano)
        return Resposta(corpo=self.zips[ano])


def _rodar(raiz, sessao, *args):
    return cli.main(["atualizar", *args], raiz=raiz, sessao=sessao, agora=AGORA)


def _estado(raiz):
    pasta = raiz / "docs" / "dados"
    if not pasta.exists():
        return {}
    return {p.name: p.read_bytes() for p in pasta.iterdir()}


def test_primeira_execucao_grava_indice_e_um_arquivo_por_ano(tmp_path, capsys):
    raiz = tmp_path / "repo"
    sessao = Sessao(tmp_path, {2024: "2025-01-10", 2025: "2025-11-20"})
    assert _rodar(raiz, sessao) == 0
    estado = _estado(raiz)
    assert sorted(estado) == ["2024.json", "2025.json", "indice.json"]
    indice = json.loads(estado["indice.json"])
    assert indice["atualizado_em"] == "2026-12-15"
    assert [(a["ano"], a["fonte_atualizada_em"], a["parcial"]) for a in indice["anos"]] == [
        (2024, "2025-01-10", False), (2025, "2025-11-20", False)]
    assert indice["anos"][0]["totais"]["pago"] == 150.0
    saida = capsys.readouterr().out
    assert "2025:" in saida and "EMPRESA" not in saida and NOME_PF not in saida


def test_nome_de_pessoa_fisica_nao_aparece_em_nenhum_arquivo(tmp_path):
    raiz = tmp_path / "repo"
    _rodar(raiz, Sessao(tmp_path, {2025: "2025-11-20"}))
    for conteudo in _estado(raiz).values():
        assert NOME_PF.encode() not in conteudo


def test_segunda_execucao_com_mesmas_datas_nao_baixa_nada(tmp_path):
    raiz = tmp_path / "repo"
    datas = {2024: "2025-01-10", 2025: "2025-11-20"}
    _rodar(raiz, Sessao(tmp_path, datas))
    antes = _estado(raiz)
    sessao = Sessao(tmp_path, datas)
    mensagem = tmp_path / "msg.txt"
    assert _rodar(raiz, sessao, "--mensagem", str(mensagem)) == 0
    assert sessao.downloads == []
    assert _estado(raiz) == antes
    assert mensagem.read_text(encoding="utf-8") == "Sem mudanças na fonte"


def test_so_baixa_o_ano_que_mudou_e_mantem_os_outros_no_indice(tmp_path):
    raiz = tmp_path / "repo"
    _rodar(raiz, Sessao(tmp_path, {2024: "2025-01-10", 2025: "2025-11-20"}))
    sessao = Sessao(tmp_path, {2024: "2025-01-10", 2025: "2026-12-01"})
    mensagem = tmp_path / "msg.txt"
    assert _rodar(raiz, sessao, "--mensagem", str(mensagem)) == 0
    assert sessao.downloads == [2025]
    indice = json.loads(_estado(raiz)["indice.json"])
    assert [(a["ano"], a["fonte_atualizada_em"]) for a in indice["anos"]] == [
        (2024, "2025-01-10"), (2025, "2026-12-01")]
    assert mensagem.read_text(encoding="utf-8") == (
        "Atualiza dados de despesas (fonte de 01/12/2026)")


def test_forcar_baixa_tudo_de_novo(tmp_path):
    raiz = tmp_path / "repo"
    datas = {2024: "2025-01-10", 2025: "2025-11-20"}
    _rodar(raiz, Sessao(tmp_path, datas))
    sessao = Sessao(tmp_path, datas)
    assert _rodar(raiz, sessao, "--forcar") == 0
    assert sorted(sessao.downloads) == [2024, 2025]


def test_ano_com_arquivo_faltando_e_baixado_de_novo(tmp_path):
    raiz = tmp_path / "repo"
    datas = {2024: "2025-01-10", 2025: "2025-11-20"}
    _rodar(raiz, Sessao(tmp_path, datas))
    (raiz / "docs" / "dados" / "2024.json").unlink()
    sessao = Sessao(tmp_path, datas)
    assert _rodar(raiz, sessao) == 0
    assert sessao.downloads == [2024]


def test_zip_corrompido_no_segundo_ano_nao_muda_nada(tmp_path, capsys):
    raiz = tmp_path / "repo"
    _rodar(raiz, Sessao(tmp_path, {2024: "2025-01-10", 2025: "2025-11-20"}))
    antes = _estado(raiz)
    sessao = Sessao(tmp_path, {2024: "2026-01-01", 2025: "2026-01-01"}, quebrar=(2025,))
    assert _rodar(raiz, sessao) == 1
    assert sessao.downloads == [2024, 2025]
    assert _estado(raiz) == antes
    assert "2025" in capsys.readouterr().err


def test_zip_corrompido_na_primeira_execucao_nao_cria_nada(tmp_path):
    raiz = tmp_path / "repo"
    sessao = Sessao(tmp_path, {2024: "2025-01-10", 2025: "2025-11-20"}, quebrar=(2025,))
    assert _rodar(raiz, sessao) == 1
    assert _estado(raiz) == {}


def test_fonte_fora_do_ar(tmp_path, capsys):
    raiz = tmp_path / "repo"
    assert _rodar(raiz, Sessao(tmp_path, {2025: "2025-11-20"}, sem_lista=True)) == 1
    assert _estado(raiz) == {}
    assert capsys.readouterr().err


def test_fonte_sem_nenhum_ano(tmp_path):
    raiz = tmp_path / "repo"
    assert _rodar(raiz, Sessao(tmp_path, {})) == 1


def test_erro_inesperado_sai_com_2_e_nao_grava(tmp_path, monkeypatch, capsys):
    raiz = tmp_path / "repo"

    def explode(*a, **k):
        raise RuntimeError("bug")

    monkeypatch.setattr(cli, "agregar_ano", explode)
    assert _rodar(raiz, Sessao(tmp_path, {2025: "2025-11-20"})) == 2
    assert _estado(raiz) == {}
    assert "Traceback" in capsys.readouterr().err


def test_validacao_reprovada_sai_com_1(tmp_path, monkeypatch):
    raiz = tmp_path / "repo"

    def reprova(_):
        raise cli.ErroDeValidacao("soma errada")

    monkeypatch.setattr(cli, "validar", reprova)
    assert _rodar(raiz, Sessao(tmp_path, {2025: "2025-11-20"})) == 1
    assert _estado(raiz) == {}


def test_ano_corrente_e_parcial(tmp_path):
    raiz = tmp_path / "repo"
    _rodar(raiz, Sessao(tmp_path, {2025: "2025-11-20", 2026: "2026-12-01"}))
    indice = json.loads(_estado(raiz)["indice.json"])
    assert [a["parcial"] for a in indice["anos"]] == [False, True]


def test_comando_obrigatorio():
    with pytest.raises(SystemExit):
        cli.main([])
