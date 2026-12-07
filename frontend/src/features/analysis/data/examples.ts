// Exemplos da tela inicial. Analise cada um antes de uma apresentação: o resultado fica no cache do
// back-end (ANALYSIS_CACHE_TTL_SECONDS) e quem clicar recebe a resposta na hora, sem esperar o modelo
export type AnalysisExample = { label: string; text: string };

export const ANALYSIS_EXAMPLES: AnalysisExample[] = [
  { label: "Morte de Warren Buffett", text: "Morre o investidor Warren Buffett aos 96 anos." },
  { label: "Vacina e DNA", text: "A vacina contra a Covid altera o DNA humano." },
  { label: "Hat-trick do Vini Jr.", text: "Vini Jr faz hat-trick e Brasil encerra 2026 com 7 a 0 sobre Singapura." },
];
