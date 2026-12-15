import test from "node:test";
import assert from "node:assert/strict";
import {
  formatarReais, formatarPercentual, variacao, chaveBusca, buscar, cardsDoAno, fraseCem,
} from "../../docs/js/logica.js";

test("formatarReais", () => {
  assert.equal(formatarReais(33061234567.8), "R$ 33,06 bi");
  assert.equal(formatarReais(5_760_000), "R$ 5,76 mi");
  assert.equal(formatarReais(12_345.6), "R$ 12,3 mil");
  assert.equal(formatarReais(999), "R$ 999");
  assert.equal(formatarReais(-1_200_000), "R$ -1,20 mi");
  assert.equal(formatarReais(0), "R$ 0");
  assert.equal(formatarReais(999_999_999), "R$ 1,00 bi");
  assert.equal(formatarReais(-999_999_999), "R$ -1,00 bi");
  assert.equal(formatarReais(999_950), "R$ 1,00 mi");
  assert.equal(formatarReais(999_994), "R$ 1,00 mi");
  assert.equal(formatarReais(999.6), "R$ 1,0 mil");
});

test("formatarPercentual", () => {
  assert.equal(formatarPercentual(19.8, 100), "19,8%");
  assert.equal(formatarPercentual(1, 0), "0,0%");
});

test("variacao", () => {
  assert.equal(variacao(112.4, 100), "+12,4%");
  assert.equal(variacao(97, 100), "-3,0%");
  assert.equal(variacao(100, 100), "+0,0%");
  assert.equal(variacao(10, 0), null);
  assert.equal(variacao(10, undefined), null);
  assert.equal(variacao(10, null), null);
});

test("chaveBusca", () => {
  assert.equal(chaveBusca("  Secretaria de   SAÚDE "), "secretaria de saude");
  assert.equal(chaveBusca("Ação"), "acao");
});

const itens = [
  { nome: "Secretaria de Estado de Saúde", tipo: "orgao", pago: 10 },
  { nome: "Novacap", tipo: "orgao", pago: 5 },
  { nome: "Saúde Mais Ltda", tipo: "credor", pago: 20 },
];

test("buscar", () => {
  assert.deepEqual(buscar(itens, "saude").map((i) => i.nome), ["Saúde Mais Ltda", "Secretaria de Estado de Saúde"]);
  assert.deepEqual(buscar(itens, "NOVACAP").map((i) => i.nome), ["Novacap"]);
  assert.deepEqual(buscar(itens, "estado saude").map((i) => i.nome), ["Secretaria de Estado de Saúde"]);
  assert.deepEqual(buscar(itens, "s"), []);
  assert.deepEqual(buscar(itens, " "), []);
  assert.equal(buscar(itens, "sa", 1).length, 1);
  assert.deepEqual(buscar(itens, "zzz"), []);
});

const indice = { anos: [
  { ano: 2023, parcial: false, fonte_atualizada_em: "2024-01-05", totais: { pago: 100 } },
  { ano: 2024, parcial: false, fonte_atualizada_em: "2025-01-05", totais: { pago: 112.4 } },
  { ano: 2025, parcial: true, fonte_atualizada_em: "2025-06-05", totais: { pago: 50 } },
] };

test("cardsDoAno", () => {
  const ano = { ano: 2024, totais: { pago: 112.4 }, areas: [{ nome: "Educação", pago: 22.48 }, { nome: "Saúde", pago: 10 }] };
  const c = cardsDoAno(ano, indice);
  assert.equal(c.pago, 112.4);
  assert.deepEqual(c.maiorArea, { nome: "Educação", pct: "20,0%" });
  assert.equal(c.variacao, "+12,4%");
  assert.equal(c.anoParcial, false);
  assert.equal(c.fonteAtualizadaEm, "2025-01-05");
});

test("cardsDoAno: parcial e primeiro ano nao tem variacao", () => {
  const parcial = cardsDoAno({ ano: 2025, totais: { pago: 50 }, areas: [{ nome: "X", pago: 25 }] }, indice);
  assert.equal(parcial.variacao, null);
  assert.equal(parcial.anoParcial, true);
  const primeiro = cardsDoAno({ ano: 2023, totais: { pago: 100 }, areas: [{ nome: "X", pago: 25 }] }, indice);
  assert.equal(primeiro.variacao, null);
});

test("fraseCem", () => {
  const areas = [{ nome: "Educação", pago: 19.8 }, { nome: "Saúde", pago: 17.4 }];
  assert.equal(fraseCem(areas, 100), "A cada R$ 100 pagos, R$ 19,80 foram para Educação e R$ 17,40 para Saúde.");
});
