"""Linha de comando: atualiza os JSONs de `docs/dados` a partir do portal."""

import argparse
import json
import sys
import tempfile
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from agregar import agregar_ano
from fonte import ANO_INICIAL, ErroDeFonte, baixar, listar_recursos
from leitura import ErroDeFormato, Relatorio, linhas_principal
from publicar import ErroDeValidacao, gravar_json, montar_indice, validar

BRASILIA = timezone(timedelta(hours=-3))
QUEDA_MAXIMA_EM_ANDAMENTO = 0.01
VARIACAO_MAXIMA_ANO_FECHADO = 0.05
RAIZ = Path(__file__).resolve().parent.parent


def _reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _inteiro(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _data_br(iso: str) -> str:
    ano, mes, dia = iso.split("-")
    return f"{dia}/{mes}/{ano}"


def _ler_json(caminho: Path) -> dict | None:
    if not caminho.exists():
        return None
    return json.loads(caminho.read_text(encoding="utf-8"))


def _conferir_regressao(ano: int, novo: float, anterior: float, em_andamento: bool) -> None:
    """Barra uma queda do total pago em relação ao JSON já publicado (sinal de arquivo truncado).

    Ano em andamento (ou publicado antes como parcial) só pode crescer, com folga de 1%;
    ano fechado pode mudar no máximo 5% para cima ou para baixo.
    """
    if anterior <= 0:
        return
    if em_andamento:
        if novo < anterior * (1 - QUEDA_MAXIMA_EM_ANDAMENTO):
            raise ErroDeValidacao(
                f"o total pago caiu de {_reais(anterior)} para {_reais(novo)}, mais de 1% "
                "num ano em andamento. Nada foi gravado; confira a fonte."
            )
    elif abs(novo - anterior) / anterior > VARIACAO_MAXIMA_ANO_FECHADO:
        raise ErroDeValidacao(
            f"o total pago mudou de {_reais(anterior)} para {_reais(novo)}, mais de 5% "
            "num ano fechado. Nada foi gravado; confira a fonte."
        )


def _atualizar(args, raiz: Path, sessao, agora: datetime) -> int:
    pasta = raiz / "docs" / "dados"
    recursos = listar_recursos(sessao)
    if not recursos:
        raise ErroDeFonte(f"A fonte não lista nenhum arquivo de {ANO_INICIAL} em diante.")

    indice_antigo = _ler_json(pasta / "indice.json") or {"anos": []}
    fontes_antigas = {a["ano"]: a["fonte_atualizada_em"] for a in indice_antigo["anos"]}
    parciais_antigos = {a["ano"] for a in indice_antigo["anos"] if a.get("parcial")}
    precisam = [
        ano
        for ano, recurso in sorted(recursos.items())
        if args.forcar
        or not (pasta / f"{ano}.json").exists()
        or fontes_antigas.get(ano) != recurso.atualizado_em
    ]

    novos: dict[int, dict] = {}
    pulados: set[int] = set()
    if precisam:
        with tempfile.TemporaryDirectory() as tmp:
            for ano in precisam:
                print(f"{ano}: baixando...", flush=True)
                zip_ = baixar(sessao, recursos[ano].url, Path(tmp) / f"Despesa_{ano}.zip")
                relatorio = Relatorio()
                try:
                    dados = agregar_ano(linhas_principal(zip_, ano, relatorio), ano)
                    anterior = _ler_json(pasta / f"{ano}.json")
                    if anterior is not None:
                        _conferir_regressao(
                            ano,
                            dados["totais"]["pago"],
                            anterior["totais"]["pago"],
                            ano == agora.year or ano in parciais_antigos,
                        )
                    if dados["totais"]["pago"] <= 0:
                        pulados.add(ano)
                        print(
                            f"Aviso: {ano}: a fonte ainda não tem pagamentos neste ano "
                            "(total pago zerado); o ano fica de fora por enquanto.",
                            flush=True,
                        )
                        continue
                    validar(dados)
                except (ErroDeFormato, ErroDeValidacao) as erro:
                    raise type(erro)(f"{ano}: {erro}") from None
                finally:
                    zip_.unlink(missing_ok=True)
                novos[ano] = dados
                print(
                    f"{ano}: {_inteiro(relatorio.lidas)} linhas, "
                    f"pago {_reais(dados['totais']['pago'])}",
                    flush=True,
                )

    publicados = {ano: r for ano, r in recursos.items() if ano not in pulados}
    if args.mensagem:
        texto = (
            "Atualiza dados de despesas (fonte de "
            f"{_data_br(max(r.atualizado_em for r in publicados.values()))})"
            if novos
            else "Sem mudanças na fonte"
        )
        Path(args.mensagem).write_text(texto, encoding="utf-8", newline="\n")
    if not novos:
        print("Sem mudanças na fonte.")
        return 0

    todos = {
        ano: novos[ano] if ano in novos else _ler_json(pasta / f"{ano}.json")
        for ano in publicados
    }
    indice = montar_indice(todos, {a: r.atualizado_em for a, r in publicados.items()}, agora)
    for ano, dados in novos.items():
        gravar_json(pasta / f"{ano}.json", dados)
    gravar_json(pasta / "indice.json", indice)
    print(f"Gravado: {len(novos)} ano(s) em {pasta}.")
    return 0


def main(argv=None, raiz: Path | None = None, sessao=None, agora: datetime | None = None) -> int:
    analisador = argparse.ArgumentParser(prog="cli", description="Despesas pagas pelo GDF.")
    comandos = analisador.add_subparsers(dest="comando", required=True)
    atualizar = comandos.add_parser("atualizar", help="baixa a fonte e atualiza docs/dados")
    atualizar.add_argument("--mensagem", metavar="ARQ", help="grava a mensagem de commit em ARQ")
    atualizar.add_argument("--forcar", action="store_true", help="baixa todos os anos de novo")
    args = analisador.parse_args(argv)

    raiz = Path(raiz) if raiz is not None else RAIZ
    sessao = sessao if sessao is not None else requests.Session()
    agora = agora if agora is not None else datetime.now(BRASILIA)
    try:
        return _atualizar(args, raiz, sessao, agora)
    except (ErroDeFonte, ErroDeFormato, ErroDeValidacao, requests.RequestException) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    except Exception:
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(main())
