// Gráficos em HTML puro. Só createElement + textContent: nenhum dado vira HTML.
import { formatarReais, formatarPercentual } from "./logica.js";

const curto = (v) => formatarReais(v).replace("R$ ", "");

function criar(doc, tag, classe, texto) {
  const el = doc.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

// dados: {nome, pago}[]; opcoes: {doc, total, sufixo, detalhes(item) -> {nome, pago}[]}
export function barrasHorizontais(dados, opcoes = {}) {
  const doc = opcoes.doc ?? globalThis.document;
  const total = opcoes.total ?? dados.reduce((s, d) => s + d.pago, 0);
  const sufixo = opcoes.sufixo ?? " do total";
  const maior = Math.max(0, ...dados.map((d) => d.pago));
  const lista = criar(doc, "ul", opcoes.classe ?? "barras");

  for (const item of dados) {
    const pct = formatarPercentual(item.pago, total);
    const li = criar(doc, "li");
    const linha = criar(doc, "div", "linha");
    const trilho = criar(doc, "span", "trilho");
    const barra = criar(doc, "span", "barra");
    barra.style.width = `${maior > 0 ? Math.round((item.pago / maior) * 1000) / 10 : 0}%`;
    trilho.appendChild(barra);
    const valor = criar(doc, "span", "valor");
    valor.appendChild(criar(doc, "b", "", curto(item.pago)));
    valor.appendChild(criar(doc, "span", "", pct));
    linha.appendChild(criar(doc, "span", "nome", item.nome));
    linha.appendChild(trilho);
    linha.appendChild(valor);
    li.appendChild(linha);

    const rotulo = `${item.nome}: ${formatarReais(item.pago)}, ${pct}${sufixo}`;
    const filhos = opcoes.detalhes ? opcoes.detalhes(item) : null;
    if (filhos && filhos.length) {
      linha.setAttribute("role", "button");
      linha.setAttribute("tabindex", "0");
      linha.setAttribute("aria-label", rotulo);
      linha.setAttribute("aria-expanded", "false");
      let sub = null;
      const alternar = () => {
        const abrir = linha.getAttribute("aria-expanded") !== "true";
        if (abrir && !sub) {
          sub = barrasHorizontais(filhos, {
            doc, total: item.pago, sufixo: ` de ${item.nome}`, classe: "barras sub",
          });
          li.appendChild(sub);
        }
        sub.hidden = !abrir;
        linha.setAttribute("aria-expanded", String(abrir));
      };
      linha.addEventListener("click", alternar);
      linha.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          alternar();
        }
      });
    } else {
      li.setAttribute("tabindex", "0");
      li.setAttribute("aria-label", rotulo);
    }
    lista.appendChild(li);
  }
  return lista;
}

// dados: {rotulo, valor, parcial, nota}[]; opcoes: {doc}
export function colunas(dados, opcoes = {}) {
  const doc = opcoes.doc ?? globalThis.document;
  const maior = Math.max(0, ...dados.map((d) => d.valor));
  const raiz = criar(doc, "div", "grafico-colunas");
  const lista = criar(doc, "ul", "colunas");
  const eixo = criar(doc, "div", "eixo");
  eixo.setAttribute("aria-hidden", "true");

  for (const d of dados) {
    const li = criar(doc, "li");
    const nome = d.parcial ? `${d.rotulo} (parcial)` : d.rotulo;
    li.setAttribute("tabindex", "0");
    li.setAttribute("aria-label", `${nome}: ${formatarReais(d.valor)}${d.nota ? `, ${d.nota}` : ""}`);
    const bi = (d.valor / 1e9).toFixed(1).replace(".", ",");
    li.appendChild(criar(doc, "small", "", d.parcial ? `${bi}*` : bi));
    const c = criar(doc, "span", d.parcial ? "c parcial" : "c");
    c.style.height = `${maior > 0 ? Math.round((d.valor / maior) * 1000) / 10 : 0}%`;
    li.appendChild(c);
    lista.appendChild(li);
    eixo.appendChild(criar(doc, "span", "", d.parcial ? `${d.rotulo}*` : d.rotulo));
  }
  raiz.appendChild(lista);
  raiz.appendChild(eixo);
  return raiz;
}

// Tabela equivalente a um gráfico. linhas: string[][]; opcoes: {doc, rodape: string[][]}
export function tabela(cabecalhos, linhas, opcoes = {}) {
  const doc = opcoes.doc ?? globalThis.document;
  const t = criar(doc, "table");
  const thead = criar(doc, "thead");
  const tr = criar(doc, "tr");
  for (const h of cabecalhos) {
    const th = criar(doc, "th", "", h);
    th.setAttribute("scope", "col");
    tr.appendChild(th);
  }
  thead.appendChild(tr);
  t.appendChild(thead);
  const corpo = (tag, rows) => {
    const sec = criar(doc, tag);
    for (const r of rows) {
      const linha = criar(doc, "tr");
      for (const cel of r) linha.appendChild(criar(doc, "td", "", cel));
      sec.appendChild(linha);
    }
    t.appendChild(sec);
  };
  corpo("tbody", linhas);
  if (opcoes.rodape) corpo("tfoot", opcoes.rodape);
  return t;
}
