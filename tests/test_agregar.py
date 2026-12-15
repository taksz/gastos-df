import json

from agregar import CORTE_BUSCA, GRUPOS, TOP_CREDORES, _cnpj_valido, agregar_ano


def linha(ug="1", nome_ug="SECRETARIA DE SAUDE", cnpj="12345678000190",
          credor="EMPRESA UM LTDA", funcao="12", nome_funcao="EDUCAÇÃO.",
          emp="0,00", liq="0,00", pago="0,00"):
    return {
        "EXERCÍCIO": "2026", "CÓDIGO UG": ug, "UG": nome_ug,
        "CNPJ CPF DO CREDOR": cnpj, "CREDOR": credor,
        "CÓDIGO FUNÇÃO": funcao, "FUNÇÃO": nome_funcao,
        "EMPENHADO": emp, "LIQUIDADO": liq, "TOTAL PAGO": pago,
    }


def base():
    return [
        linha(emp="100,00", liq="90,00", pago="80,00"),
        linha(emp="50,00", liq="40,00", pago="20.000,00"),
        linha(ug="2", nome_ug="NOVACAP", cnpj="98765432000100",
              credor="EMPRESA DOIS SA", funcao="10", nome_funcao="SAÚDE.",
              pago="500,00"),
        linha(ug="2", nome_ug="NOVACAP", cnpj="***000001**",
              credor="FULANA DE TESTE", funcao="10", nome_funcao="SAÚDE.",
              pago="300,00"),
        linha(ug="2", nome_ug="NOVACAP", cnpj="12345678901",
              credor="BELTRANO DE TESTE", funcao="10", nome_funcao="SAÚDE.",
              pago="200,00"),
    ]


def test_constantes():
    assert GRUPOS == (
        ("folha", "Folha de pagamento e programas"),
        ("repasses", "Repasses entre órgãos do GDF"),
        ("pessoas", "Pessoas físicas"),
    )
    assert TOP_CREDORES == 100
    assert CORTE_BUSCA == 250000


def _agrupados(r):
    return {g["grupo"]: g["pago"] for g in r["agrupados"]}


def test_totais_e_consistencia():
    r = agregar_ano(base(), 2026)
    assert r["ano"] == 2026
    assert r["totais"] == {"empenhado": 150.0, "liquidado": 130.0, "pago": 21080.0}
    assert abs(sum(a["pago"] for a in r["areas"]) - r["totais"]["pago"]) < 0.01
    assert abs(sum(o["pago"] for o in r["orgaos"]) - r["totais"]["pago"]) < 0.01
    assert set(r) == {"ano", "totais", "areas", "orgaos", "credores_top",
                      "agrupados", "busca"}


def test_pessoas_somadas_e_sem_nome():
    r = agregar_ano(base(), 2026)
    assert _agrupados(r) == {"folha": 0.0, "repasses": 0.0, "pessoas": 500.0}
    texto = json.dumps(r, ensure_ascii=False)
    assert "FULANA" not in texto and "Fulana" not in texto
    assert "BELTRANO" not in texto and "Beltrano" not in texto
    assert "***000001**" not in texto and "12345678901" not in texto


def test_credor_pj_com_duas_linhas_aparece_uma_vez():
    r = agregar_ano(base(), 2026)
    nomes = [c["nome"] for c in r["credores_top"]]
    assert nomes.count("Empresa Um LTDA") == 1
    assert r["credores_top"][0] == {"nome": "Empresa Um LTDA", "pago": 20080.0}


def test_nome_da_area_limpo():
    r = agregar_ano(base(), 2026)
    assert "Educação" in [a["nome"] for a in r["areas"]]
    assert "Saúde" in [a["nome"] for a in r["areas"]]
    assert r["areas"][0]["nome"] == "Educação"


def test_empate_ordenado_por_nome():
    linhas = [
        linha(ug="1", nome_ug="ZETA", cnpj="11111111000111", credor="ZETA SA", pago="5,00"),
        linha(ug="2", nome_ug="ALFA", cnpj="22222222000122", credor="ALFA SA", pago="5,00"),
    ]
    r = agregar_ano(linhas, 2026)
    assert [o["nome"] for o in r["orgaos"]] == ["Alfa", "Zeta"]
    assert [c["nome"] for c in r["credores_top"]] == ["Alfa SA", "Zeta SA"]


def test_busca_corte():
    acima = f"{int(CORTE_BUSCA) + 1:,}".replace(",", ".") + ",00"
    abaixo = f"{int(CORTE_BUSCA) - 1:,}".replace(",", ".") + ",00"
    linhas = [
        linha(emp=acima, pago=acima),
        linha(ug="2", nome_ug="NOVACAP", cnpj="98765432000100",
              credor="EMPRESA DOIS SA", emp=abaixo, pago=abaixo),
    ]
    r = agregar_ano(linhas, 2026)
    credores = [b for b in r["busca"] if b["tipo"] == "credor"]
    assert [c["nome"] for c in credores] == ["Empresa Um LTDA"]
    orgaos = [b for b in r["busca"] if b["tipo"] == "orgao"]
    assert len(orgaos) == 2
    assert all(set(b) == {"nome", "tipo", "pago"} for b in r["busca"])
    assert [b["pago"] for b in r["busca"]] == sorted(
        (b["pago"] for b in r["busca"]), reverse=True)
    assert all(b["pago"] >= float(CORTE_BUSCA) for b in credores)


def test_zero_fora_das_listas_mas_nos_totais():
    linhas = [linha(emp="10,00", pago="0,00"), linha(ug="2", nome_ug="OUTRO", pago="1,00")]
    r = agregar_ano(linhas, 2026)
    assert r["totais"]["empenhado"] == 10.0
    assert len(r["orgaos"]) == 1


def test_negativos_em_areas_e_orgaos_mas_nao_em_credores():
    linhas = [linha(pago="-5,00"), linha(ug="2", nome_ug="OUTRO", cnpj="22222222000122",
                                         credor="OUTRA SA", pago="3,00")]
    r = agregar_ano(linhas, 2026)
    assert any(o["pago"] == -5.0 for o in r["orgaos"])
    assert [c["nome"] for c in r["credores_top"]] == ["Outra SA"]
    assert r["totais"]["pago"] == -2.0


def test_top_5_orgaos_por_area_e_top_credores():
    linhas = [
        linha(ug=str(i), nome_ug=f"ORGAO {i:02d}", cnpj=f"1{i:013d}",
              credor=f"CREDOR {i:03d}", pago=f"{i},00")
        for i in range(1, 121)
    ]
    r = agregar_ano(linhas, 2026)
    assert len(r["areas"][0]["orgaos"]) == 5
    assert r["areas"][0]["orgaos"][0]["pago"] == 120.0
    assert len(r["credores_top"]) == TOP_CREDORES
    assert len(r["orgaos"]) == 120


def test_primeira_ocorrencia_define_nome():
    linhas = [linha(nome_ug="PRIMEIRO NOME", pago="1,00"),
              linha(nome_ug="SEGUNDO NOME", pago="1,00")]
    r = agregar_ano(linhas, 2026)
    assert [o["nome"] for o in r["orgaos"]] == ["Primeiro Nome"]


def _com_pj_cpf(nome):
    linhas = [
        linha(emp="900,00", pago="900,00"),
        linha(cnpj="12345678000195", credor=nome, emp="700,00", pago="700,00"),
    ]
    return agregar_ano(linhas, 2026)


def test_mei_com_cpf_no_nome_vai_para_pessoas_fisicas():
    for nome in ("FULANO DE TESTE 12345678901", "FULANO DE TESTE 123.456.789-01"):
        r = _com_pj_cpf(nome)
        saida = json.dumps(r, ensure_ascii=False)
        assert "FULANO" not in saida.upper() and "12345678901" not in saida
        assert "123.456" not in saida
        assert _agrupados(r)["pessoas"] == 700.0
        assert [c["nome"] for c in r["credores_top"]] == ["Empresa Um LTDA"]


def test_cpf_truncado_em_50_caracteres_nao_vaza():
    nome = "FULANO DE TESTE DA SILVA SAURO DOS SANTOS PEREIRA"[:41] + "123456789"
    assert len(nome) == 50 and nome[-9:].isdigit()
    r = _com_pj_cpf(nome)
    saida = json.dumps(r, ensure_ascii=False)
    assert "FULANO" not in saida.upper() and "123456789" not in saida
    assert _agrupados(r)["pessoas"] == 700.0


def test_empresa_com_numero_no_nome_continua_pj():
    r = _com_pj_cpf("EMPRESA 2024 LTDA")
    assert "Empresa 2024 LTDA" in [c["nome"] for c in r["credores_top"]]
    assert _agrupados(r)["pessoas"] == 0.0


def test_documento_de_14_digitos_comecando_com_000_vai_para_pessoas():
    # "000" + 11 dígitos inventados, sem dígitos verificadores de CNPJ: parece CPF completado
    linhas = [
        linha(emp="900,00", pago="900,00"),
        linha(cnpj="00012345678901", credor="CICRANO INVENTADO", emp="40,00", pago="40,00"),
    ]
    r = agregar_ano(linhas, 2026)
    saida = json.dumps(r, ensure_ascii=False)
    assert "CICRANO" not in saida.upper() and "12345678901" not in saida
    assert _agrupados(r)["pessoas"] == 40.0
    assert [c["nome"] for c in r["credores_top"]] == ["Empresa Um LTDA"]


def test_cnpj_valido_comecando_com_000_continua_empresa():
    # dígitos verificadores corretos (como os CNPJs de bancos públicos que começam com 00000)
    linhas = [linha(cnpj="00098765000106", credor="BANCO INVENTADO LTDA", emp="40,00", pago="40,00")]
    r = agregar_ano(linhas, 2026)
    assert [c["nome"] for c in r["credores_top"]] == ["Banco Inventado LTDA"]
    assert _agrupados(r)["pessoas"] == 0.0


def test_digitos_verificadores_do_cnpj():
    assert _cnpj_valido("00000000000191")  # CNPJ público do Banco do Brasil
    assert _cnpj_valido("00098765000106")
    assert not _cnpj_valido("00000000000192")
    assert not _cnpj_valido("00012345678901")


def test_documento_de_14_caracteres_nao_numerico_nao_e_pj():
    linhas = [linha(cnpj="1234567800019X", credor="QUASE EMPRESA", emp="5,00", pago="5,00")]
    r = agregar_ano(linhas, 2026)
    assert r["credores_top"] == []
    assert _agrupados(r)["pessoas"] == 5.0


def test_cada_formato_de_documento_cai_no_grupo_certo():
    linhas = [
        linha(cnpj="12AB3456789", credor="FOLHA DE PAGAMENTO TESTE", emp="10,00", pago="10,00"),
        linha(cnpj="100101-00001", credor="REPASSE INVENTADO", emp="20,00", pago="20,00"),
        linha(cnpj="***000001**", credor="CICRANA INVENTADA", emp="30,00", pago="30,00"),
        linha(cnpj="", credor="SEM DOCUMENTO", emp="40,00", pago="40,00"),
        linha(cnpj="12345678000190", credor="EMPRESA REAL LTDA", emp="50,00", pago="50,00"),
    ]
    r = agregar_ano(linhas, 2026)
    assert [g["grupo"] for g in r["agrupados"]] == ["folha", "repasses", "pessoas"]
    assert _agrupados(r) == {"folha": 10.0, "repasses": 20.0, "pessoas": 70.0}
    assert [c["nome"] for c in r["credores_top"]] == ["Empresa Real LTDA"]
    texto = json.dumps(r, ensure_ascii=False).upper()
    for nome in ("FOLHA DE PAGAMENTO TESTE", "REPASSE INVENTADO", "CICRANA", "SEM DOCUMENTO"):
        assert nome not in texto


def test_agrupados_sempre_presentes_mesmo_zerados():
    r = agregar_ano([linha(emp="5,00", pago="5,00")], 2026)
    assert _agrupados(r) == {"folha": 0.0, "repasses": 0.0, "pessoas": 0.0}
