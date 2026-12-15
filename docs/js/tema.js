// Aplica o tema salvo antes da pintura. Sem tema salvo, vale prefers-color-scheme.
try {
  const t = localStorage.getItem("tema");
  if (t === "claro" || t === "escuro") document.documentElement.dataset.tema = t;
} catch (_) {
  /* localStorage indisponível: segue o sistema */
}
