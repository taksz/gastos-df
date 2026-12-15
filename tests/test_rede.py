import pytest
import requests

from fonte import listar_recursos

pytestmark = pytest.mark.rede


def test_lista_os_anos_reais_da_fonte():
    recursos = listar_recursos(requests.Session())
    assert 2019 in recursos and 2026 in recursos
    assert recursos[2026].url.startswith("https://dados.df.gov.br/")
