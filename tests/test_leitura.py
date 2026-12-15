import zipfile
import zlib

import pytest

from fabrica import CABECALHO_PRINCIPAL, SEPARADOR, criar_zip
from leitura import COLUNAS_PRINCIPAL, ErroDeFormato, Relatorio, linhas_principal


def _linha(i: int) -> dict:
    return {
        "EXERCÍCIO": "2024",
        "CÓDIGO UG": "100101",
        "UG": "SECRETARIA DE EDUCAÇÃO",
        "CNPJ CPF DO CREDOR": "00000000000191",
        "CREDOR": f"EMPRESA FICTÍCIA {i}",
        "CÓDIGO FUNÇÃO": "12",
        "FUNÇÃO": "EDUCAÇÃO.",
        "EMPENHADO": "1000,50",
        "LIQUIDADO": "900,00",
        "TOTAL PAGO": ",00",
    }


def _quebrada(n: int) -> list[str]:
    return [f'"2024"{SEPARADOR}"so duas colunas {i}"' for i in range(n)]


def test_le_tres_linhas_com_acentos(tmp_path):
    zip_ = criar_zip(tmp_path, 2024, [_linha(i) for i in range(3)])
    rel = Relatorio()
    linhas = list(linhas_principal(zip_, 2024, rel))
    assert len(linhas) == 3
    assert linhas[0]["FUNÇÃO"] == "EDUCAÇÃO."
    assert linhas[0]["UG"] == "SECRETARIA DE EDUCAÇÃO"
    assert linhas[0]["TOTAL PAGO"] == ",00"
    assert set(linhas[0]) == set(COLUNAS_PRINCIPAL)
    assert (rel.lidas, rel.puladas) == (3, 0)


def test_funciona_sem_relatorio(tmp_path):
    zip_ = criar_zip(tmp_path, 2024, [_linha(0)])
    assert len(list(linhas_principal(zip_, 2024))) == 1


def test_coluna_faltando(tmp_path):
    cab = [c for c in CABECALHO_PRINCIPAL if c != "TOTAL PAGO"]
    zip_ = criar_zip(tmp_path, 2024, [_linha(0)], cabecalho=cab)
    with pytest.raises(ErroDeFormato, match="TOTAL PAGO"):
        list(linhas_principal(zip_, 2024))


def test_zip_sem_o_csv(tmp_path):
    caminho = tmp_path / "Despesa_2024.zip"
    with zipfile.ZipFile(caminho, "w") as zf:
        zf.writestr("Despesa_2024/Outro_2024.csv", "x")
    with pytest.raises(ErroDeFormato):
        list(linhas_principal(caminho, 2024))


def test_arquivo_que_nao_e_zip(tmp_path):
    caminho = tmp_path / "Despesa_2024.zip"
    caminho.write_bytes(b"<html>erro</html>")
    with pytest.raises(ErroDeFormato):
        list(linhas_principal(caminho, 2024))


def test_uma_quebrada_em_2000_e_pulada(tmp_path):
    zip_ = criar_zip(
        tmp_path, 2024, [_linha(i) for i in range(1999)], linhas_cruas=_quebrada(1)
    )
    rel = Relatorio()
    linhas = list(linhas_principal(zip_, 2024, rel))
    assert len(linhas) == 1999
    assert (rel.lidas, rel.puladas) == (1999, 1)


def test_tres_quebradas_em_mil_falha(tmp_path):
    zip_ = criar_zip(
        tmp_path, 2024, [_linha(i) for i in range(997)], linhas_cruas=_quebrada(3)
    )
    with pytest.raises(ErroDeFormato, match="puladas"):
        list(linhas_principal(zip_, 2024))


def test_fluxo_deflate_corrompido_vira_erro_de_formato(tmp_path):
    zip_ = criar_zip(tmp_path, 2024, [_linha(i) for i in range(3000)])
    dados = bytearray(zip_.read_bytes())
    meio = len(dados) // 2
    for i in range(meio, meio + 40):
        dados[i] ^= 0xFF
    zip_.write_bytes(bytes(dados))
    with pytest.raises(ErroDeFormato):
        list(linhas_principal(zip_, 2024))


@pytest.mark.parametrize("erro", [zlib.error("corrompido"), EOFError("truncado")])
def test_erro_de_descompressao_vira_erro_de_formato(tmp_path, monkeypatch, erro):
    zip_ = criar_zip(tmp_path, 2024, [_linha(0)])

    def _quebra(self, *args, **kwargs):
        raise erro

    monkeypatch.setattr(zipfile.ZipExtFile, "read", _quebra)
    monkeypatch.setattr(zipfile.ZipExtFile, "read1", _quebra)
    with pytest.raises(ErroDeFormato):
        list(linhas_principal(zip_, 2024))
