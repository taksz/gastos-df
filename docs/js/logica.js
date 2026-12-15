// Lógica pura do site (sem DOM, sem dependências).

const virgula = (n, casas) => n.toFixed(casas).replace(".", ",");

export function formatarReais(v) {
  const abs = Math.abs(v);
  // Arredonda antes de escolher a unidade: 999.999.999 vira "1,00 bi", não "1000,00 mi".
  const unidades = [
    { div: 1, casas: 0, sufixo: "" },
    { div: 1e3, casas: 1, sufixo: " mil" },
    { div: 1e6, casas: 2, sufixo: " mi" },
    { div: 1e9, casas: 2, sufixo: " bi" },
  ];
  let i = 0;
  while (i < unidades.length - 1 && abs >= unidades[i + 1].div) i++;
  const arredondar = (u) => Number((abs / u.div).toFixed(u.casas));
  if (i < unidades.length - 1 && arredondar(unidades[i]) >= 1000) i++;
  const u = unidades[i];
  const valor = v < 0 ? -arredondar(u) : arredondar(u);
  return `R$ ${virgula(valor, u.casas)}${u.sufixo}`;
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
  const chave = chaveBusca(termo);
  if (chave.length < 2) return [];
  const palavras = chave.split(" ");
  return itens
    .filter((item) => {
      const alvo = chaveDe(item);
      return palavras.every((p) => alvo.includes(p));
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
