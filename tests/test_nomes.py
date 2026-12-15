import pytest

from nomes import chave_busca, limpar


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("EDUCAÇÃO.", "Educação"),
        ("PREVIDÊNCIA SOCIAL.", "Previdência Social"),
        (
            "INSTITUTO DE PREV. DOS SERVIDORES DO DF - IPREV/DF",
            "Instituto de Prev. dos Servidores do DF - IPREV/DF",
        ),
        ("  SECRETARIA   DE SAÚDE  ", "Secretaria de Saúde"),
        ("DE OLHO DA TELA", "De Olho da Tela"),
        ("NOVACAP", "NOVACAP"),
        ("EMPRESA XYZ LTDA", "Empresa Xyz LTDA"),
        ("COMPANHIA DE SANEAMENTO - CAESB", "Companhia de Saneamento - CAESB"),
        ("SECRETARIA - DESENVOLVIMENTO SOCIAL", "Secretaria - Desenvolvimento Social"),
    ],
)
def test_limpar(texto, esperado):
    assert limpar(texto) == esperado


def test_chave_busca():
    assert chave_busca("  Saúde   PÚBLICA ") == "saude publica"
    assert chave_busca("NOVACAP") == chave_busca("Novacap")
