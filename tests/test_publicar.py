import copy
import json
from datetime import datetime

import pytest

from publicar import ErroDeValidacao, gravar_json, montar_indice, validar


def ano_valido(ano=2025):
    return {
        "ano": ano,
        "totais": {"empenhado": 1500.0, "liquidado": 1200.0, "pago": 1000.0},
        "areas": [
            {"nome": "Saúde", "pago": 600.0, "orgaos": [{"nome": "SES", "pago": 600.0}]},
            {"nome": "Educação", "pago": 400.0, "orgaos": [{"nome": "SEE", "pago": 400.0}]},
        ],
        "orgaos": [{"nome": "SES", "pago": 600.0}, {"nome": "SEE", "pago": 400.0}],
        "credores_top": [{"nome": "Empresa X", "pago": 300.0}],
        "agrupados": [
            {"grupo": "folha", "nome": "Folha de pagamento e programas", "pago": 10.0},
            {"grupo": "repasses", "nome": "Repasses entre órgãos do GDF", "pago": 20.0},
            {"grupo": "pessoas", "nome": "Pessoas físicas", "pago": 30.0},
        ],
        "busca": [{"nome": "SES", "tipo": "orgao", "pago": 600.0}],
    }


def test_valido_passa():
    validar(ano_valido())


def test_tolerancia_de_um_real():
    d = ano_valido()
    d["areas"][0]["pago"] = 600.9
    validar(d)


def test_areas_somando_errado():
    d = ano_valido()
    d["areas"][0]["pago"] = 700.0
    with pytest.raises(ErroDeValidacao, match="2025: a soma das áreas"):
        validar(d)


def test_orgaos_somando_errado():
    d = ano_valido()
    d["orgaos"][0]["pago"] = 100.0
    with pytest.raises(ErroDeValidacao, match="a soma dos órgãos"):
        validar(d)


def test_total_zero_ou_negativo():
    d = ano_valido()
    d["totais"]["pago"] = 0.0
    with pytest.raises(ErroDeValidacao):
        validar(d)


def test_pago_maior_que_empenhado():
    d = ano_valido()
    d["totais"]["empenhado"] = 500.0
    with pytest.raises(ErroDeValidacao, match="empenhado"):
        validar(d)


@pytest.mark.parametrize(
    "mexer",
    [
        lambda d: d["areas"][0]["orgaos"][0].update(pago=-1.0),
        lambda d: d["credores_top"][0].update(pago=-1.0),
        lambda d: d["busca"][0].update(pago=-1.0),
        lambda d: d["agrupados"][1].update(pago=-1.0),
    ],
)
def test_negativos_em_listas(mexer):
    d = ano_valido()
    mexer(d)
    with pytest.raises(ErroDeValidacao, match="negativo"):
        validar(d)


def test_negativo_em_area_e_orgao():
    d = ano_valido()
    d["areas"].append({"nome": "X", "pago": -5.0, "orgaos": []})
    d["areas"][0]["pago"] = 605.0
    with pytest.raises(ErroDeValidacao, match="negativo"):
        validar(d)
    d = ano_valido()
    d["orgaos"].append({"nome": "Y", "pago": -5.0})
    d["orgaos"][0]["pago"] = 605.0
    with pytest.raises(ErroDeValidacao, match="negativo"):
        validar(d)


def test_gravar_json_atomico(tmp_path):
    destino = tmp_path / "sub" / "2025.json"
    dados = ano_valido()
    gravar_json(destino, dados)
    texto = destino.read_text(encoding="utf-8")
    assert texto.endswith("}\n")
    assert "Saúde" in texto
    assert json.loads(texto) == dados
    assert list(destino.parent.glob("*.tmp")) == []
    gravar_json(destino, {"a": 1})
    assert json.loads(destino.read_text(encoding="utf-8")) == {"a": 1}


def test_gravar_json_erro_limpa_temporario(tmp_path):
    destino = tmp_path / "x.json"
    destino.write_text("antigo", encoding="utf-8")
    with pytest.raises(TypeError):
        gravar_json(destino, {"a": object()})
    assert destino.read_text(encoding="utf-8") == "antigo"
    assert list(tmp_path.glob("*.tmp")) == []


def test_montar_indice():
    anos = {2026: ano_valido(2026), 2024: ano_valido(2024), 2025: ano_valido(2025)}
    fontes = {2026: "2026-11-27", 2024: "2025-01-10", 2025: "2026-01-05"}
    antes = copy.deepcopy(anos)
    idx = montar_indice(anos, fontes, datetime(2026, 12, 15, 8, 0))
    assert idx["versao"] == 1
    assert idx["atualizado_em"] == "2026-12-15"
    assert [a["ano"] for a in idx["anos"]] == [2024, 2025, 2026]
    assert [a["parcial"] for a in idx["anos"]] == [False, False, True]
    assert idx["anos"][2]["fonte_atualizada_em"] == "2026-11-27"
    assert idx["anos"][0]["totais"] == anos[2024]["totais"]
    assert anos == antes


@pytest.mark.parametrize(
    "mexer",
    [
        lambda d: d["agrupados"].pop(),
        lambda d: d["agrupados"].reverse(),
        lambda d: d["agrupados"][0].update(grupo="outro"),
        lambda d: d.update(agrupados=[]),
    ],
)
def test_agrupados_exatos_e_na_ordem(mexer):
    d = ano_valido()
    mexer(d)
    with pytest.raises(ErroDeValidacao, match="agrupados"):
        validar(d)
