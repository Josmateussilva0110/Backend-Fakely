import { SEARCH_QUERY_LENGTH } from "../../../config/constants";

type FactChecker = { name: string; domain: string; description: string };

// Domínios fixos: o texto do usuário entra só na busca, nunca no endereço do site
export const FACT_CHECKERS: FactChecker[] = [
  { name: "Aos Fatos", domain: "aosfatos.org", description: "Checagem e monitoramento do discurso público" },
  { name: "Agência Lupa", domain: "lupa.news", description: "Checagem de fatos e desinformação" },
  { name: "Fato ou Fake", domain: "g1.globo.com", description: "Checagem do grupo Globo" },
  { name: "Estadão Verifica", domain: "estadao.com.br", description: "Checagem do jornal Estadão" },
  { name: "Projeto Comprova", domain: "projetocomprova.com.br", description: "Rede de veículos que checa conteúdo viral" },
  { name: "Boatos.org", domain: "boatos.org", description: "Banco de boatos já desmentidos" },
];

export function factCheckSearchUrl(domain: string, topic: string): string {
  const query = `site:${domain} ${topic.slice(0, SEARCH_QUERY_LENGTH)}`;
  return `https://www.google.com/search?q=${encodeURIComponent(query)}`;
}
