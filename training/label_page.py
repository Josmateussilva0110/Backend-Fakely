"""Página local para rotular pares (frase, checagem) com uma tecla por par.

A página traz títulos e trechos de terceiros: é gerada em training/cache/ (fora do Git) e abre direto
no navegador, sem servidor. Não mostra o que o sistema decidiu, para não enviesar o rótulo. O progresso
fica no navegador (localStorage) e o botão "Exportar" baixa os rótulos no formato de
tests/data/evidence_pairs.json, para juntar com `python -m training.evidence_pairs --merge arquivo.json`.
"""

import json
from collections.abc import Iterable
from typing import Any

# Campos que a pessoa precisa ler; relevância, nota do modelo e posição ficam de fora de propósito
PAGE_FIELDS = ("case_id", "veracity", "claim", "kind", "url", "source", "title", "rumor", "excerpt")


def page_items(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pares agrupados por caso (a frase é lida uma vez), na ordem em que chegaram."""
    by_case: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_case.setdefault(row["case_id"], []).append({field: row.get(field) for field in PAGE_FIELDS})
    return [item for items in by_case.values() for item in items]


def render_page(items: list[dict[str, Any]], storage_key: str) -> str:
    # "</" dentro do JSON fecharia a tag <script>; o texto de terceiros só entra no DOM como textContent
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    return PAGE_TEMPLATE.replace("__DATA__", data).replace("__STORAGE_KEY__", json.dumps(storage_key))


PAGE_TEMPLATE = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Rotular pares · Fakely</title>
<style>
  :root { --ink:#15302F; --muted:#5E7472; --accent:#0E6B6E; --soft:#D6E8E7; --warm:#B4532A; --bg:#F1F4F3; }
  * { box-sizing: border-box; }
  body { margin: 0; font: 17px/1.45 system-ui, sans-serif; color: var(--ink); background: var(--bg); }
  header { position: sticky; top: 0; background: var(--ink); color: #F1F4F3; padding: 12px 24px;
           display: flex; gap: 24px; align-items: center; flex-wrap: wrap; }
  header b { font-size: 20px; }
  .bar { flex: 1; min-width: 160px; height: 10px; background: #2F5856; border-radius: 6px; overflow: hidden; }
  .bar span { display: block; height: 100%; background: #7CC4BF; }
  button { font: inherit; border: 0; border-radius: 8px; padding: 8px 14px; cursor: pointer; }
  main { max-width: 980px; margin: 24px auto; padding: 0 24px; }
  .help { color: var(--muted); font-size: 15px; margin-bottom: 16px; }
  .claim { background: #fff; border-left: 6px solid var(--accent); padding: 16px 20px; border-radius: 8px; }
  .claim small { color: var(--muted); display: block; margin-bottom: 4px; }
  .claim p { margin: 0; font-size: 21px; font-weight: 600; }
  .card { background: #fff; margin-top: 16px; padding: 20px; border-radius: 10px; border: 2px solid #C9D6D4; }
  .card h2 { font-size: 20px; margin: 4px 0 8px; }
  .label { color: var(--muted); font-size: 13px; text-transform: uppercase; letter-spacing: 1px; }
  .rumor { background: var(--soft); padding: 10px 12px; border-radius: 6px; margin: 8px 0; }
  .excerpt { color: var(--muted); }
  .keys { display: flex; gap: 12px; margin-top: 16px; flex-wrap: wrap; }
  .k1 { background: var(--accent); color: #fff; } .k2 { background: var(--warm); color: #fff; }
  .k3 { background: #E2E9E8; color: var(--ink); } .nav { background: #E2E9E8; color: var(--ink); }
  .done { font-weight: 600; margin-top: 12px; }
  a { color: var(--accent); }
</style>
</head>
<body>
<header>
  <b>Rotular pares</b><span id="count"></span><div class="bar"><span id="progress"></span></div>
  <button class="nav" id="next-open">Próximo sem rótulo (N)</button>
  <button class="k1" id="export">Exportar rótulos</button>
</header>
<main>
  <p class="help">A checagem julga <b>a mesma alegação</b> da frase? <b>Mesma</b>: mesmo sujeito e mesma
  ação; detalhe a mais na checagem não impede. <b>Só um detalhe</b>: a checagem desmente só um detalhe da
  frase (conta como outra). Notícia "sem fato a checar" (previsão) é sempre outra.<br>
  Teclas: <b>1</b> mesma · <b>2</b> outra · <b>3</b> só um detalhe · <b>←/→</b> anterior/próximo ·
  <b>N</b> próximo sem rótulo · <b>0</b> apaga o rótulo. O progresso fica salvo neste navegador.</p>
  <div class="claim"><small id="case"></small><p id="claim"></p></div>
  <div class="card">
    <span class="label" id="source"></span>
    <h2 id="title"></h2>
    <div class="rumor" id="rumor-box"><span class="label">Alegação julgada</span><div id="rumor"></div></div>
    <p class="excerpt" id="excerpt"></p>
    <a id="link" target="_blank" rel="noopener noreferrer">abrir a página</a>
    <div class="keys">
      <button class="k1" data-label="same">1 · Mesma alegação</button>
      <button class="k2" data-label="other">2 · Outra</button>
      <button class="k3" data-label="detail">3 · Só um detalhe</button>
    </div>
    <p class="done" id="current"></p>
  </div>
</main>
<script type="application/json" id="data">__DATA__</script>
<script>
const items = JSON.parse(document.getElementById("data").textContent);
const KEY = __STORAGE_KEY__;
const labels = JSON.parse(localStorage.getItem(KEY) || "{}");
const NAMES = { same: "mesma alegação", other: "outra", detail: "só um detalhe" };
const id = (item) => item.case_id + " " + item.url;
let index = Math.max(0, items.findIndex((item) => !labels[id(item)]));
const $ = (name) => document.getElementById(name);

function show() {
  const item = items[index];
  $("case").textContent = item.case_id + " · notícia " + (item.veracity === "true" ? "verdadeira" :
    item.veracity === "false" ? "falsa" : "sem fato a checar");
  $("claim").textContent = item.claim;
  $("source").textContent = item.source;
  $("title").textContent = item.title;
  $("rumor-box").hidden = !item.rumor || item.rumor === item.title;
  $("rumor").textContent = item.rumor || "";
  $("excerpt").textContent = item.excerpt || "";
  $("link").href = item.url;
  const label = labels[id(item)];
  $("current").textContent = label ? "Marcado: " + NAMES[label] : "";
  const done = items.filter((it) => labels[id(it)]).length;
  $("count").textContent = (index + 1) + " de " + items.length + " · " + done + " rotulados";
  $("progress").style.width = (100 * done / items.length) + "%";
}

function mark(label) {
  const key = id(items[index]);
  if (label) labels[key] = label; else delete labels[key];
  localStorage.setItem(KEY, JSON.stringify(labels));
  if (label && index < items.length - 1) index += 1;
  show();
}

function nextOpen() {
  const after = items.findIndex((item, i) => i > index && !labels[id(item)]);
  const any = items.findIndex((item) => !labels[id(item)]);
  index = after >= 0 ? after : any >= 0 ? any : index;
  show();
}

function exportLabels() {
  const pairs = items.filter((item) => labels[id(item)]).map((item) => ({
    case_id: item.case_id, kind: item.kind, url: item.url, label: labels[id(item)] === "same",
  }));
  const blob = new Blob([JSON.stringify({ pairs }, null, 1)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "rotulos.json";
  link.click();
}

document.addEventListener("keydown", (event) => {
  if (event.key === "1") mark("same");
  else if (event.key === "2") mark("other");
  else if (event.key === "3") mark("detail");
  else if (event.key === "0") mark(null);
  else if (event.key === "ArrowRight" && index < items.length - 1) { index += 1; show(); }
  else if (event.key === "ArrowLeft" && index > 0) { index -= 1; show(); }
  else if (event.key.toLowerCase() === "n") nextOpen();
});
document.querySelectorAll("[data-label]").forEach((button) =>
  button.addEventListener("click", () => mark(button.dataset.label)));
$("next-open").addEventListener("click", nextOpen);
$("export").addEventListener("click", exportLabels);
show();
</script>
</body>
</html>
"""
