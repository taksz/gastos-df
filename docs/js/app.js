// Página: carrega os JSONs, preenche os números, gráficos, tabelas e busca.
// Todo texto vindo dos dados entra por textContent.
import {
  formatarReais, formatarPercentual, variacao, chaveBusca, buscar, cardsDoAno, fraseCem,
} from "./logica.js";
import { barrasHorizontais, colunas, tabela } from "./graficos.js";

const FONTE = "https://dados.df.gov.br/datasets/detalhes#/portal-da-transparencia-despesas-da-administracao-publica-do-distrito-federal";
const TOP_CREDORES = 15;
const NOTAS_GRUPO = {
  folha: "Salários, aposentadorias, bolsas e programas pagos em lista; não há nomes individuais.",
  repasses: "Dinheiro que passa de um órgão do GDF para outro (fundos, previdência).",
  pessoas: "Pagamentos a pessoas; por privacidade, os nomes não aparecem aqui.",
};

const $ = (id) => document.getElementById(id);
const data = (iso) => (iso ? iso.split("-").reverse().join("/") : "—");
const curto = (v) => formatarReais(v).replace("R$ ", "");

function trocar(alvo, ...filhos) {
  alvo.replaceChildren(...filhos);
}

function criar(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

// ---------- tema ----------
const sistemaEscuro = window.matchMedia("(prefers-color-scheme: dark)");
function temaAtual() {
  return document.documentElement.dataset.tema ?? (sistemaEscuro.matches ? "escuro" : "claro");
}
function rotularTema() {
  $("tema").textContent = temaAtual() === "escuro" ? "Tema claro" : "Tema escuro";
}
$("tema").addEventListener("click", () => {
  const novo = temaAtual() === "escuro" ? "claro" : "escuro";
  document.documentElement.dataset.tema = novo;
  try {
    localStorage.setItem("tema", novo);
  } catch (_) {
    /* sem persistência */
  }
  rotularTema();
});
sistemaEscuro.addEventListener("change", rotularTema);
rotularTema();

// ---------- dados ----------
const cache = new Map();
function carregar(caminho) {
  if (!cache.has(caminho)) {
    const p = fetch(caminho).then((r) => {
      if (!r.ok) throw new Error(`${caminho}: HTTP ${r.status}`);
      return r.json();
    });
    p.catch(() => cache.delete(caminho));
    cache.set(caminho, p);
  }
  return cache.get(caminho);
}

function mostrarErro(oque) {
  const el = $("erro");
  if (!oque) {
    el.hidden = true;
    trocar(el);
    return;
  }
  const link = criar("a", "", "Veja os dados na fonte");
  link.href = FONTE;
  trocar(el, document.createTextNode(`Não foi possível carregar ${oque}. `), link, document.createTextNode("."));
  el.hidden = false;
}

// ---------- estado ----------
let indice = null;
let anoAtual = null;
let itensBusca = [];
let pedido = 0;

// ---------- anos ----------
function desenharAnos() {
  const grupo = $("anos");
  trocar(grupo);
  for (const a of indice.anos) {
    const b = criar("button", a.parcial ? "parcial" : "", String(a.ano));
    b.type = "button";
    if (a.parcial) b.setAttribute("aria-label", `${a.ano} (parcial)`);
    b.setAttribute("aria-pressed", String(a.ano === anoAtual));
    b.addEventListener("click", () => selecionar(a.ano));
    grupo.appendChild(b);
  }
}

function desenharAnoAAno() {
  const anos = indice.anos;
  const dados = anos.map((a, i) => ({
    rotulo: String(a.ano),
    valor: a.totais.pago,
    parcial: a.parcial,
    nota: a.parcial
      ? `dados até ${data(a.fonte_atualizada_em)}`
      : i > 0 ? `${variacao(a.totais.pago, anos[i - 1].totais.pago)} sobre ${anos[i - 1].ano}` : "",
  }));
  trocar($("anos-grafico"), colunas(dados));
  const linhas = anos.map((a, i) => [
    a.parcial ? `${a.ano} (parcial)` : String(a.ano),
    formatarReais(a.totais.pago),
    !a.parcial && i > 0 ? variacao(a.totais.pago, anos[i - 1].totais.pago) : "—",
  ]);
  trocar($("anos-tabela"), tabela(["Ano", "Pago", "Variação"], linhas));
  const parcial = anos.find((a) => a.parcial);
  $("anos-legenda").hidden = !parcial;
  if (parcial) {
    $("anos-legenda-texto").textContent = `${parcial.ano}: ano em andamento, dados até ${data(parcial.fonte_atualizada_em)}`;
  }
}

// ---------- números ----------
function carregandoNumeros(ano) {
  $("numeros").setAttribute("aria-busy", "true");
  $("n-pago-rotulo").textContent = `Pago em ${ano}`;
  $("n-selo").hidden = true;
  for (const id of ["n-pago", "n-area", "n-var"]) $(id).textContent = "—";
  for (const id of ["n-area-nota", "n-var-nota"]) $(id).textContent = "";
  $("n-pago-nota").textContent = "Carregando dados…";
}

function desenharNumeros(dados) {
  const c = cardsDoAno(dados, indice);
  const pos = indice.anos.findIndex((a) => a.ano === dados.ano);
  const anterior = pos > 0 ? indice.anos[pos - 1] : null;

  $("numeros").removeAttribute("aria-busy");
  $("n-pago-rotulo").textContent = `Pago em ${dados.ano}`;
  $("n-selo").hidden = !c.anoParcial;
  $("n-pago").textContent = formatarReais(c.pago);
  $("n-pago-nota").textContent = c.anoParcial ? `Dados até ${data(c.fonteAtualizadaEm)}` : "Ano completo";

  $("n-area").textContent = c.maiorArea ? c.maiorArea.nome : "—";
  $("n-area-nota").textContent = c.maiorArea ? `${c.maiorArea.pct} do total` : "";

  $("n-var-rotulo").textContent = anterior ? `Comparado a ${anterior.ano}` : "Comparado ao ano anterior";
  $("n-var").textContent = c.variacao ?? "—";
  const nota = $("n-var-nota");
  if (c.anoParcial) {
    trocar(nota, criar("span", "ipe", "Ano em andamento"), document.createTextNode(": comparação só para anos fechados"));
  } else if (!anterior) {
    nota.textContent = "Primeiro ano da série";
  } else {
    nota.textContent = `Em ${anterior.ano}: ${formatarReais(anterior.totais.pago)}`;
  }
}

// ---------- seções do ano ----------
function desenharAreas(dados) {
  const total = dados.totais.pago;
  const areas = dados.areas;
  $("cem").textContent = areas.length >= 2 ? fraseCem(areas, total) : "";
  trocar($("areas"), barrasHorizontais(areas, { total, detalhes: (a) => a.orgaos.slice(0, 5) }));
  const linhas = areas.map((a) => [a.nome, formatarReais(a.pago), formatarPercentual(a.pago, total)]);
  trocar($("areas-tabela"), tabela(["Área", "Pago", "% do total"], linhas));
}

function desenharCredores(dados) {
  const total = dados.totais.pago;
  const top = dados.credores_top.slice(0, TOP_CREDORES);
  trocar($("credores"), barrasHorizontais(top, { total }));
  const grupos = Array.isArray(dados.agrupados) ? dados.agrupados : [];
  $("somados").hidden = !grupos.length;
  trocar($("somados-lista"), ...grupos.map((g) => {
    const li = criar("li");
    li.appendChild(criar("span", "nome", g.nome));
    const valor = criar("span", "valor");
    valor.appendChild(criar("b", "", curto(g.pago)));
    valor.appendChild(criar("span", "", formatarPercentual(g.pago, total)));
    li.appendChild(valor);
    if (NOTAS_GRUPO[g.grupo]) li.appendChild(criar("p", "nota", NOTAS_GRUPO[g.grupo]));
    return li;
  }));
  const linhas = top.map((c, i) => [`${i + 1}`, c.nome, formatarReais(c.pago), formatarPercentual(c.pago, total)]);
  const rodape = grupos.map((g) => ["", `${g.nome} (somado)`, formatarReais(g.pago), formatarPercentual(g.pago, total)]);
  trocar($("credores-tabela"), tabela(["#", "Nome", "Pago", "% do total"], linhas, { rodape: rodape.length ? rodape : undefined }));
}

function limparAno() {
  for (const id of ["areas", "areas-tabela", "credores", "credores-tabela", "resultados"]) trocar($(id));
  $("cem").textContent = "";
  trocar($("somados-lista"));
  $("somados").hidden = true;
  $("busca-estado").textContent = "";
  itensBusca = [];
}

// ---------- busca ----------
function atualizarBusca() {
  const termo = $("busca").value;
  const lista = $("resultados");
  const estado = $("busca-estado");
  if (chaveBusca(termo).length < 2) {
    trocar(lista);
    estado.textContent = "";
    return;
  }
  const achados = buscar(itensBusca, termo);
  if (!achados.length) {
    trocar(lista);
    estado.textContent = `Nada encontrado para “${termo.trim()}”`;
    return;
  }
  estado.textContent = achados.length === 20 ? "Os 20 maiores resultados" : `${achados.length} resultado${achados.length > 1 ? "s" : ""}`;
  trocar(lista, ...achados.map((item) => {
    const li = criar("li");
    li.appendChild(criar("span", "nome", item.nome));
    li.appendChild(criar("span", "tag", item.tipo === "orgao" ? "Órgão" : "Fornecedor"));
    li.appendChild(criar("span", "valor", formatarReais(item.pago)));
    return li;
  }));
}
$("busca").addEventListener("input", atualizarBusca);

// ---------- seleção de ano ----------
async function selecionar(ano) {
  anoAtual = ano;
  const meu = ++pedido;
  for (const b of $("anos").children) b.setAttribute("aria-pressed", String(b.textContent === String(ano)));
  const entrada = indice.anos.find((a) => a.ano === ano);
  $("fonte-ano").textContent = entrada ? `Arquivo de ${ano} na fonte: ${data(entrada.fonte_atualizada_em)}.` : "";
  carregandoNumeros(ano);
  try {
    const dados = await carregar(`dados/${ano}.json`);
    if (meu !== pedido) return;
    mostrarErro(null);
    desenharNumeros(dados);
    desenharAreas(dados);
    desenharCredores(dados);
    itensBusca = dados.busca;
    atualizarBusca();
  } catch (e) {
    if (meu !== pedido) return;
    console.warn(e);
    $("numeros").removeAttribute("aria-busy");
    $("n-pago-nota").textContent = "";
    limparAno();
    mostrarErro(`os dados de ${ano}`);
  }
}

async function iniciar() {
  try {
    indice = await carregar("dados/indice.json");
  } catch (e) {
    console.warn(e);
    $("n-pago-nota").textContent = "";
    mostrarErro("a lista de anos");
    return;
  }
  if (!indice.anos || !indice.anos.length) {
    $("n-pago-nota").textContent = "";
    mostrarErro("a lista de anos");
    return;
  }
  $("atualizado").textContent = `Dados atualizados em ${data(indice.atualizado_em)}`;
  anoAtual = indice.anos[indice.anos.length - 1].ano;
  desenharAnos();
  desenharAnoAAno();
  selecionar(anoAtual);
}

iniciar();
