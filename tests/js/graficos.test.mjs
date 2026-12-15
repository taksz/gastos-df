import test from "node:test";
import assert from "node:assert/strict";
import { barrasHorizontais, colunas, tabela } from "../../docs/js/graficos.js";

// DOM mínimo falso: só o que graficos.js pode usar. innerHTML e afins explodem.
class No {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.attrs = {};
    this.style = {};
    this.className = "";
    this.hidden = false;
    this.ouvintes = {};
    this._texto = "";
  }
  get textContent() {
    return this._texto + this.children.map((c) => c.textContent).join("");
  }
  set textContent(v) {
    this.children = [];
    this._texto = String(v);
  }
  appendChild(filho) {
    this.children.push(filho);
    return filho;
  }
  append(...filhos) {
    filhos.forEach((f) => this.appendChild(f));
  }
  setAttribute(nome, valor) {
    this.attrs[nome] = String(valor);
  }
  getAttribute(nome) {
    return nome in this.attrs ? this.attrs[nome] : null;
  }
  addEventListener(tipo, fn) {
    (this.ouvintes[tipo] ??= []).push(fn);
  }
  disparar(tipo, evento = {}) {
    const e = { preventDefault() {}, ...evento };
    (this.ouvintes[tipo] ?? []).forEach((fn) => fn(e));
  }
  set innerHTML(_) {
    throw new Error("innerHTML proibido");
  }
  set outerHTML(_) {
    throw new Error("outerHTML proibido");
  }
  insertAdjacentHTML() {
    throw new Error("insertAdjacentHTML proibido");
  }
}

const doc = {
  createElement: (tag) => new No(tag),
  createElementNS: (_ns, tag) => new No(tag),
};

function todos(raiz) {
  return [raiz, ...raiz.children.flatMap(todos)];
}
const comClasse = (raiz, classe) =>
  todos(raiz).filter((n) => n.className.split(" ").includes(classe));

const AREAS = [
  { nome: "Educação", pago: 200, orgaos: [{ nome: "Secretaria de Educação", pago: 150 }] },
  { nome: "<script>alert(1)</script>", pago: 100, orgaos: [] },
  { nome: "Saúde & \"Cia\"", pago: 50, orgaos: [] },
];

test("barrasHorizontais: nome hostil vira texto, nunca elemento", () => {
  const raiz = barrasHorizontais(AREAS, { doc });
  const tags = todos(raiz).map((n) => n.tagName);
  assert.ok(!tags.includes("SCRIPT"));
  const nomes = comClasse(raiz, "nome").map((n) => n.textContent);
  assert.deepEqual(nomes, AREAS.map((a) => a.nome));
  assert.match(raiz.textContent, /<script>alert\(1\)<\/script>/);
});

test("barrasHorizontais: uma barra por item, largura proporcional ao maior", () => {
  const raiz = barrasHorizontais(AREAS, { doc });
  const barras = comClasse(raiz, "barra");
  assert.equal(barras.length, AREAS.length);
  assert.deepEqual(barras.map((b) => b.style.width), ["100%", "50%", "25%"]);
});

test("barrasHorizontais: cada item é focável e tem rótulo com nome, valor e percentual", () => {
  const raiz = barrasHorizontais(AREAS, { doc, total: 400 });
  const focaveis = todos(raiz).filter((n) => n.getAttribute("tabindex") === "0");
  assert.equal(focaveis.length, AREAS.length);
  assert.equal(focaveis[0].getAttribute("aria-label"), "Educação: R$ 200, 50,0% do total");
  assert.equal(focaveis[1].getAttribute("aria-label"), "<script>alert(1)</script>: R$ 100, 25,0% do total");
});

test("barrasHorizontais: lista vazia não quebra", () => {
  const raiz = barrasHorizontais([], { doc });
  assert.equal(comClasse(raiz, "barra").length, 0);
});

test("barrasHorizontais: detalhes abrem e fecham com clique e teclado", () => {
  const raiz = barrasHorizontais(AREAS, { doc, detalhes: (a) => a.orgaos });
  const botoes = todos(raiz).filter((n) => n.getAttribute("role") === "button");
  // Só quem tem detalhes vira botão; os outros continuam focáveis.
  assert.equal(botoes.length, 1);
  assert.equal(todos(raiz).filter((n) => n.getAttribute("tabindex") === "0").length, AREAS.length);
  const b = botoes[0];
  assert.equal(b.getAttribute("aria-expanded"), "false");
  b.disparar("click");
  assert.equal(b.getAttribute("aria-expanded"), "true");
  const sub = comClasse(raiz, "sub");
  assert.equal(sub.length, 1);
  assert.equal(sub[0].hidden, false);
  assert.match(sub[0].textContent, /Secretaria de Educação/);
  b.disparar("click");
  assert.equal(b.getAttribute("aria-expanded"), "false");
  assert.equal(sub[0].hidden, true);
  b.disparar("keydown", { key: "Enter" });
  assert.equal(b.getAttribute("aria-expanded"), "true");
  b.disparar("keydown", { key: " " });
  assert.equal(b.getAttribute("aria-expanded"), "false");
  b.disparar("keydown", { key: "a" });
  assert.equal(b.getAttribute("aria-expanded"), "false");
});

test("colunas: uma coluna por item, altura proporcional, parcial marcado", () => {
  const dados = [
    { rotulo: "2025", valor: 40 },
    { rotulo: "<b>x</b>", valor: 20, parcial: true, nota: "dados até 27/11/2026" },
  ];
  const raiz = colunas(dados, { doc });
  const cols = comClasse(raiz, "c");
  assert.equal(cols.length, 2);
  assert.deepEqual(cols.map((c) => c.style.height), ["100%", "50%"]);
  assert.ok(cols[1].className.includes("parcial"));
  assert.ok(!cols[0].className.includes("parcial"));
  assert.ok(!todos(raiz).some((n) => n.tagName === "B"));
  const focaveis = todos(raiz).filter((n) => n.getAttribute("tabindex") === "0");
  assert.equal(focaveis.length, 2);
  assert.equal(focaveis[1].getAttribute("aria-label"), "<b>x</b> (parcial): R$ 20, dados até 27/11/2026");
});

test("tabela: cabeçalho e linhas como texto", () => {
  const t = tabela(["Nome", "Pago"], [["<img src=x onerror=alert(1)>", "R$ 1"]], { doc });
  assert.equal(t.tagName, "TABLE");
  assert.ok(!todos(t).some((n) => n.tagName === "IMG"));
  assert.equal(todos(t).filter((n) => n.tagName === "TH").length, 2);
  assert.equal(todos(t).filter((n) => n.tagName === "TD").length, 2);
  assert.match(t.textContent, /<img src=x onerror=alert\(1\)>/);
});
