import { SEARCH_QUERY_LENGTH } from "../../../config/constants";

type FactChecker = { name: string; domain: string; description: string };

// Os mesmos sites que o back-end consulta (app/data/verification_sources.json); mude nos dois lugares.
// A API Google Fact Check Tools fica de fora: não é um site onde a pessoa possa buscar.
// Domínios fixos: o texto do usuário entra só na busca, nunca no endereço do site
export const FACT_CHECKERS: FactChecker[] = [
  { name: "Boatos.org", domain: "boatos.org", description: "Banco de boatos já desmentidos" },
  { name: "E-farsas", domain: "e-farsas.com", description: "Checagem de boatos que circulam na internet" },
  { name: "Agência Pública", domain: "apublica.org", description: "Agência de jornalismo investigativo" },
  { name: "Folha de S.Paulo", domain: "folha.uol.com.br", description: "Jornal diário" },
  { name: "Veja", domain: "veja.abril.com.br", description: "Revista semanal de notícias" },
  { name: "Agência Brasil", domain: "agenciabrasil.ebc.com.br", description: "Agência pública de notícias" },
  { name: "Poder360", domain: "poder360.com.br", description: "Jornal digital de política" },
];

export function factCheckSearchUrl(domain: string, topic: string): string {
  const query = `site:${domain} ${topic.slice(0, SEARCH_QUERY_LENGTH)}`;
  return `https://www.google.com/search?q=${encodeURIComponent(query)}`;
}

// Fontes que o back-end consulta, para textos da interface (inclui a API do Google, que não tem link de busca)
const SEARCHED_SOURCES = [...FACT_CHECKERS.map((checker) => checker.name), "Google Fact Check Tools"];

export const searchedSourcesText = new Intl.ListFormat("pt-BR", { type: "conjunction" }).format(SEARCHED_SOURCES);
