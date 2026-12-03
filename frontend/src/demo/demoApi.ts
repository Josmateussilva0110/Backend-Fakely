import { API_URL } from "../config/env";
import { addToHistory, clearHistory } from "../features/analysis/hooks/useHistory";
import type { NewsAnalysis } from "../features/analysis/types";
import copa from "./fixtures/PsLDljuHuOT0mRx6WVwN1Q.json";
import ivermectina from "./fixtures/buQ-M_-Yr_6ZlUQJTX-6mw.json";
import nasa from "./fixtures/DoL_XUDNNOibnEan8vlDSA.json";
import nvidia from "./fixtures/6jTEy2boe9nvb8pAJCu5Ww.json";

// Respostas reais da API, gravadas de GET /news-analyses/{id}; o formato é o de NewsAnalysis (types.ts)
const FIXTURES = [copa, ivermectina, nasa, nvidia] as unknown as NewsAnalysis[];

// Texto enviado → análise gravada: basta uma das palavras (sem acento, minúsculas) aparecer
const MATCHERS: { analysis: NewsAnalysis; words: string[] }[] = [
  { analysis: FIXTURES[0], words: ["copa"] },
  { analysis: FIXTURES[1], words: ["ivermectina"] },
  { analysis: FIXTURES[2], words: ["nasa", "escuridao"] },
  { analysis: FIXTURES[3], words: ["jensen", "nvidia"] },
];

// Espera de uma análise na demonstração: dá tempo de ver a tela de progresso
const DEMO_ANALYSIS_DELAY_MS = 3500;

const NOT_RECORDED_MESSAGE =
  "Nesta demonstração só dá para analisar os exemplos gravados: Copa do Mundo feminina de 2027, ivermectina, a escuridão anunciada pela Nasa ou Jensen Huang na Nvidia.";

function normalize(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function findById(id: string): NewsAnalysis | undefined {
  return FIXTURES.find((analysis) => analysis.id === id);
}

function findByText(body: BodyInit | null | undefined): NewsAnalysis | undefined {
  if (typeof body !== "string") return undefined;
  const payload: { text?: string; url?: string } = JSON.parse(body);
  const sent = normalize(payload.text ?? payload.url ?? "");
  return MATCHERS.find(({ words }) => words.some((word) => sent.includes(word)))?.analysis;
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function answer(path: string, init: RequestInit | undefined): Promise<Response> {
  const method = init?.method ?? "GET";
  const detail = path.match(/^\/news-analyses\/([^/?]+)$/);

  if (method === "GET" && detail) {
    const analysis = findById(decodeURIComponent(detail[1]));
    return analysis ? json(200, analysis) : json(404, { detail: "Análise não encontrada." });
  }

  if (method === "POST" && path === "/news-analyses") {
    await wait(DEMO_ANALYSIS_DELAY_MS);
    const analysis = findByText(init?.body);
    if (analysis) return json(201, analysis);
    return json(422, { detail: "Dados inválidos.", errors: [{ field: "text", message: NOT_RECORDED_MESSAGE }] });
  }

  return json(404, { detail: "Recurso indisponível na demonstração." });
}

// Recriado a cada carregamento: um histórico salvo numa versão anterior da demonstração pode
// apontar para análises que não estão mais gravadas
function seedHistory() {
  clearHistory();
  // O último adicionado fica no topo: a análise verdadeira aparece primeiro
  [...FIXTURES].reverse().forEach(addToHistory);
}

/** Troca as chamadas à API por respostas gravadas. Só o build de demonstração chama isto. */
export function installDemoApi() {
  const realFetch = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    if (!url.startsWith(API_URL)) return realFetch(input, init);
    return answer(url.slice(API_URL.length), init);
  };
  seedHistory();
}
