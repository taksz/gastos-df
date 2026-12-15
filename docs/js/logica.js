// Lógica pura do site (sem DOM, sem dependências).

const virgula = (n, casas) => n.toFixed(casas).replace(".", ",");

export function formatarReais(v) {
  const abs = Math.abs(v);
  if (abs >= 1e9) return `R$ ${virgula(v / 1e9, 2)} bi`;
  if (abs >= 1e6) return `R$ ${virgula(v / 1e6, 2)} mi`;
  if (abs >= 1e3) return `R$ ${virgula(v / 1e3, 1)} mil`;
  return `R$ ${virgula(Math.round(v), 0)}`;
}

export function formatarPercentual(parte, total) {
  if (!total) return "0,0%";
  return `${virgula((parte / total) * 100, 1)}%`;
}

export function variacao(atual, anterior) {
  if (!anterior) return null;
  const pct = ((atual - anterior) / anterior) * 100;
  return `${pct >= 0 ? "+" : ""}${virgula(pct, 1)}%`;
}

export function chaveBusca(texto) {
  return String(texto)
    .toLowerCase()
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}

const chaves = new WeakMap();
function chaveDe(item) {
  let c = chaves.get(item);
  if (c === undefined) {
    c = chaveBusca(item.nome);
    chaves.set(item, c);
  }
  return c;
}

export function buscar(itens, termo, limite = 20) {
  const palavras = chaveBusca(termo).split(" ").filter(Boolean);
  if (chaveBusca(termo).length < 2) return [];
  return itens
    .filter((item) => {
      const chave = chaveDe(item);
      return palavras.every((p) => chave.includes(p));
    })
    .sort((a, b) => b.pago - a.pago)
    .slice(0, limite);
}

export function cardsDoAno(anoDict, indice) {
  const pago = anoDict.totais.pago;
  const pos = indice.anos.findIndex((a) => a.ano === anoDict.ano);
  const entrada = pos >= 0 ? indice.anos[pos] : null;
  const anterior = pos > 0 ? indice.anos[pos - 1] : null;
  const anoParcial = Boolean(entrada && entrada.parcial);
  const area = anoDict.areas[0];
  return {
    pago,
    maiorArea: area ? { nome: area.nome, pct: formatarPercentual(area.pago, pago) } : null,
    variacao: anoParcial || !anterior ? null : variacao(pago, anterior.totais.pago),
    anoParcial,
    fonteAtualizadaEm: entrada ? entrada.fonte_atualizada_em : null,
  };
}

export function fraseCem(areas, total) {
  const valor = (a) => virgula((a.pago / total) * 100, 2);
  const [a, b] = areas;
  return `A cada R$ 100 pagos, R$ ${valor(a)} foram para ${a.nome} e R$ ${valor(b)} para ${b.nome}.`;
}
