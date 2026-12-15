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


def test_conectores_ampliados_e_crase():
    assert limpar("ESSENCIAL À JUSTIÇA") == "Essencial à Justiça"
    assert limpar("SECRETARIA PARA O DESENVOLVIMENTO COM ENERGIA") == (
        "Secretaria para o Desenvolvimento com Energia")


def test_sigla_em_cada_parte_de_palavra_com_hifen():
    assert limpar("DETRAN-DF") == "DETRAN-DF"
    assert limpar("BRASIL-NOVACAP") == "Brasil-NOVACAP"
    assert limpar("INSTITUTO DF-INAS") == "Instituto DF-INAS"


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("EMPRESA INVENTADA S.A.", "Empresa Inventada S.A."),
        ("EMPRESA INVENTADA S/A", "Empresa Inventada S/A"),
        ("G&E SERVICOS INVENTADOS", "G&E Servicos Inventados"),
        ("EMPRESA INVENTADA S.A", "Empresa Inventada S.A"),
        ("BANCO DO BRASIL S.A.", "Banco do Brasil S.A."),
        ("EMPRESA XYZ LTDA.", "Empresa Xyz LTDA."),
        ("EMPRESA S.A. FILIAL INVENTADA", "Empresa S.A. Filial Inventada"),
        ("EMPRESA INVENTADA - S.A.", "Empresa Inventada - S.A."),
        ("JOAO E MARIA", "Joao e Maria"),
    ],
)
def test_abreviacoes_de_letras_em_maiusculas(texto, esperado):
    assert limpar(texto) == esperado


def test_ponto_final_de_palavra_comum_continua_saindo():
    assert limpar("ASSISTÊNCIA SOCIAL.") == "Assistência Social"
    assert limpar("INSTITUTO DO DF-INAS.") == "Instituto do DF-INAS"
    assert limpar("CAMARA LEGISLATIVA INVENTADA - CLDF.") == "Camara Legislativa Inventada - CLDF"
    assert limpar("EMPRESA INVENTADA EIRELI.") == "Empresa Inventada EIRELI."
