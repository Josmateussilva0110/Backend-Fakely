// Aplica o tema salvo antes da primeira pintura, para a página não piscar no tema errado.
// Arquivo separado (e não inline) para a hospedagem poder usar CSP com script-src 'self'.
// A chave "fakely:theme" é STORAGE_KEYS.theme em src/config/constants.ts: mude nos dois lugares
(function () {
  var theme = null;
  try { theme = JSON.parse(localStorage.getItem("fakely:theme")); } catch {}
  if (theme !== "light" && theme !== "dark") {
    theme = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }
  document.documentElement.dataset.theme = theme;
  // Barra de status do celular no tema escolhido, mesmo quando ele difere do tema do sistema
  // (a mesma troca está em src/features/theme/useTheme.ts)
  document.querySelectorAll('meta[name="theme-color"]').forEach(function (meta) {
    meta.media = meta.dataset.theme === theme ? "all" : "not all";
  });
})();
