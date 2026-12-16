# gastos-df

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/requests-HTTP-2C5BB4?style=flat" alt="requests" />
  <img src="https://img.shields.io/badge/JavaScript-sem_depend%C3%AAncias-F7DF1E?style=flat&logo=javascript&logoColor=black" alt="JavaScript sem dependências" />
  <img src="https://img.shields.io/badge/GitHub_Actions-testes_e_publica%C3%A7%C3%A3o-2088FF?style=flat&logo=githubactions&logoColor=white" alt="GitHub Actions" />
  <img src="https://img.shields.io/badge/GitHub_Pages-p%C3%A1gina-222222?style=flat&logo=github&logoColor=white" alt="GitHub Pages" />
  <img src="https://img.shields.io/badge/tests-pytest-0A9EDC?style=flat&logo=pytest&logoColor=white" alt="pytest" />
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green?style=flat" alt="Licença MIT" />
  <a href="https://github.com/taksz/gastos-df/actions/workflows/publicar.yml"><img src="https://github.com/taksz/gastos-df/actions/workflows/publicar.yml/badge.svg" alt="Status dos testes e da publicação" /></a>
</p>

Site que mostra **para onde vai o dinheiro do Distrito Federal**: quanto o governo pagou, em quê e para quem, de 2019 até hoje, com os dados abertos oficiais. Um robô em Python atualiza os números uma vez por mês, e o GitHub Actions testa e publica a página.

**Demonstração ao vivo:** [taksz.github.io/gastos-df](https://taksz.github.io/gastos-df/)

<p align="center">
  <img src="imgs/pagina-claro.png" alt="Página do gastos-df no tema claro, com o total pago em 2026 e as despesas por área" width="48%" />
  <img src="imgs/pagina-escuro.png" alt="Página do gastos-df no tema escuro" width="48%" />
</p>

## O que o site mostra

- O total pago em cada ano (2026 aparece como parcial, com a data até onde a fonte vai). Para comparação: 2019 somou R$ 24,61 bi, 2025 somou R$ 43,34 bi e 2026 (fonte até 27/11) somava R$ 33,06 bi na coleta de 15/12/2026.
- A divisão por área (Educação, Saúde, Previdência Social e outras), com o detalhe de cada uma.
- A evolução ano a ano, de 2019 até hoje.
- Quem mais recebeu: as empresas e entidades com os maiores pagamentos.
- Uma busca por órgão e por fornecedor.
- Folha de pagamento e programas coletivos juntos pesam cerca de 46% do total em 2026, e por isso aparecem em linhas próprias.
- Tema claro e escuro, e layout que funciona no celular.

## Como funciona

```text
dados.df.gov.br (ZIP anual) ─► ler o CSV ─► agregar o ano
        ─► validar ─► gravar docs/dados/AAAA.json e indice.json
        ─► commit e push ─► o workflow testa e publica a pasta docs/ no GitHub Pages
```

- **Robô:** `python src/cli.py atualizar` consulta a fonte, baixa os anos e gera um JSON por ano, mais um `indice.json`.
- **Página:** HTML, CSS e JavaScript puros, sem build (os gráficos são elementos HTML criados no JavaScript, sem biblioteca). Ela só lê os JSON de `docs/dados/`. Textos dos dados entram na tela como texto, nunca como HTML.
- **Atualização mensal:** roda no computador do dono com `.\atualizar.ps1`, que chama o robô, faz o commit só se os dados mudaram e dá push. O push dispara o workflow `publicar.yml`, que roda os testes e publica a página.
- **Por que não roda no Actions:** o portal `dados.df.gov.br` não responde aos servidores do GitHub. Em dezembro de 2026, seis tentativas seguidas, em duas execuções, terminaram em tempo esgotado, enquanto do Brasil a mesma consulta responde em menos de um segundo. A listagem tenta três vezes, com esperas de 10 s e 30 s, antes de desistir.
- **Tudo ou nada:** os arquivos só são gravados depois de todos os anos baixados e validados. Se a fonte cair ou um ZIP vier corrompido, nada em `docs/dados` muda e o comando sai com erro.
- **Trava contra queda:** se o total pago de um ano cair mais de 1% (ou um ano fechado mudar mais de 5%) em relação ao que já está publicado, nada é gravado. Um ano novo ainda sem pagamentos é pulado com um aviso.
- **Mês sem mudança:** se a fonte não mudou, não há commit.

## De onde vêm os dados

**Conjunto:** [Portal da Transparência: despesas da administração pública do Distrito Federal](https://dados.df.gov.br/datasets/detalhes#/portal-da-transparencia-despesas-da-administracao-publica-do-distrito-federal), do portal de dados abertos do GDF, licença CC-BY.

- **Formato:** um ZIP com uma pasta por ano. Os CSV são em latin-1, com o separador `¨` e decimal com vírgula.
- **Exclusões:** CEB, CAESB, TERRACAP e BRB ficam de fora.
- **Diferença para o painel oficial:** os totais daqui podem não bater com o painel do Portal da Transparência, porque o recorte, as exclusões acima e o momento da coleta não são os mesmos. O site usa o arquivo aberto, não o painel.
- **Por que não há série mês a mês:** o arquivo de pagamentos tinha linhas quebradas e misturava pagamentos de outros anos. Por isso o site mostra só totais por ano.

## Privacidade

- Só entra como empresa ou entidade o credor com CNPJ de 14 dígitos. Folha de pagamento, programas coletivos, repasses entre órgãos do GDF e pessoas físicas aparecem apenas como linhas somadas.
- Um credor cujo nome tem uma sequência de 5 ou mais dígitos (por exemplo, um MEI com o CPF do dono no nome) é tratado como pessoa física.
- A busca lista fornecedores só a partir de R$ 250 mil por ano (`CORTE_BUSCA = 250000`), valor escolhido para manter cada arquivo de ano com até 300 KB.
- MEIs cuja razão social é o nome de uma pessoa aparecem como empresas, como no portal oficial.
- Os testes usam só linhas inventadas.

## Como rodar

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash no Windows; PowerShell: .venv\Scripts\activate; Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python src/cli.py atualizar            # baixa e grava os JSON em docs/dados
python src/cli.py atualizar --forcar   # baixa todos os anos de novo
python -m http.server 8000 --directory docs   # página em http://localhost:8000
```

Atualização do mês, com commit e push (PowerShell, depois de criar o `.venv`):

```powershell
.\atualizar.ps1
```

## Testes

```bash
pip install -r requirements-dev.txt
python -m pytest --cov=src --cov-fail-under=90   # sem internet
python -m pytest -m rede                         # consulta a fonte de verdade
node --test tests/js/                            # lógica e gráficos da página
```

Os testes de Python rodam sem rede e cobrem leitura, agregação, validação, privacidade (procurando nomes inventados em todo o JSON gerado) e falhas da fonte. Os de JavaScript cobrem a lógica, a busca com acento e caixa diferentes e os gráficos com texto hostil. O mesmo conjunto roda no Actions a cada push, antes de publicar.

## Estrutura

```text
gastos-df/
├── .github/workflows/publicar.yml    # testes e publicação a cada push
├── atualizar.ps1     # atualização mensal: robô, commit e push
├── src/
│   ├── cli.py        # linha de comando: atualizar
│   ├── fonte.py      # API do portal e download do ZIP
│   ├── leitura.py    # CSV dentro do ZIP
│   ├── agregar.py    # totais do ano
│   ├── publicar.py   # valida e grava os JSON
│   ├── numeros.py    # conversões de valores
│   └── nomes.py      # nomes e regras de privacidade
├── docs/             # publicado no GitHub Pages
│   ├── index.html  style.css
│   ├── js/           # app, gráficos, lógica e tema
│   └── dados/        # um JSON por ano e o indice.json
├── tests/            # pytest e node --test
├── imgs/             # capturas da página
├── requirements.txt  requirements-dev.txt  pytest.ini
└── LICENSE
```

## Licença

Código sob licença MIT (veja `LICENSE`). Os dados são do Governo do Distrito Federal, sob CC-BY.
