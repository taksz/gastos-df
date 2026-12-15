"""Validação e gravação dos JSONs publicados."""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

TOLERANCIA = 1.00
GRUPOS_ESPERADOS = ("folha", "repasses", "pessoas")


class ErroDeValidacao(Exception):
    """Os dados de um ano não passaram nas verificações de consistência."""


def _valores_pago(d: dict):
    for area in d["areas"]:
        yield "áreas", area["pago"]
        for orgao in area["orgaos"]:
            yield "órgãos das áreas", orgao["pago"]
    for orgao in d["orgaos"]:
        yield "órgãos", orgao["pago"]
    for credor in d["credores_top"]:
        yield "credores", credor["pago"]
    for item in d["busca"]:
        yield "busca", item["pago"]
    for grupo in d["agrupados"]:
        yield "agrupados", grupo["pago"]


def validar(ano_dict: dict) -> None:
    ano = ano_dict["ano"]
    totais = ano_dict["totais"]
    pago = totais["pago"]

    if [g.get("grupo") for g in ano_dict["agrupados"]] != list(GRUPOS_ESPERADOS):
        raise ErroDeValidacao(
            f"Ano {ano}: os agrupados devem ser exatamente {', '.join(GRUPOS_ESPERADOS)}."
        )
    for onde, valor in _valores_pago(ano_dict):
        if valor < 0:
            raise ErroDeValidacao(f"Ano {ano}: valor negativo em {onde}.")
    if pago <= 0:
        raise ErroDeValidacao(f"Ano {ano}: o total pago deve ser maior que zero.")
    for nome, lista in (("das áreas", ano_dict["areas"]), ("dos órgãos", ano_dict["orgaos"])):
        soma = sum(i["pago"] for i in lista)
        if abs(soma - pago) > TOLERANCIA:
            raise ErroDeValidacao(
                f"Ano {ano}: a soma {nome} ({soma:.2f}) não bate com o total pago ({pago:.2f})."
            )
    if pago > totais["empenhado"] + 1:
        raise ErroDeValidacao(f"Ano {ano}: o total pago excede o empenhado.")


def gravar_json(caminho: Path, dados: dict) -> None:
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(
        dir=caminho.parent, delete=False, suffix=".tmp", mode="w", encoding="utf-8", newline="\n"
    )
    try:
        with tmp:
            json.dump(dados, tmp, ensure_ascii=False, indent=1, sort_keys=False)
            tmp.write("\n")
        os.replace(tmp.name, caminho)
    except BaseException:
        Path(tmp.name).unlink(missing_ok=True)
        raise


def montar_indice(anos: dict[int, dict], fontes: dict[int, str], agora: datetime) -> dict:
    return {
        "versao": 1,
        "atualizado_em": agora.date().isoformat(),
        "anos": [
            {
                "ano": ano,
                "fonte_atualizada_em": fontes[ano],
                "parcial": ano == agora.year,
                "totais": anos[ano]["totais"],
            }
            for ano in sorted(anos)
        ],
    }
