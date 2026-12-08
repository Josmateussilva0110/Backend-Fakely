import { SEARCH_QUERY_LENGTH } from "../../../config/constants";
import type { EvidenceCategory } from "../types";

// Mesmos nomes da categoria do back-end (app/data/source_registry.json)
type FactCheckerGroup = Extract<EvidenceCategory, "fact_checker" | "news_outlet">;
type FactChecker = { name: string; domain: string; description: string; group: FactCheckerGroup };

// Os mesmos sites que o back-end consulta (app/data/verification_sources.json), com o grupo igual à categoria
// do cadastro (app/data/source_registry.json); mude nos três lugares.
// A API Google Fact Check Tools fica de fora: não é um site onde a pessoa possa buscar.
// Domínios fixos: o texto do usuário entra só na busca, nunca no endereço do site
export const FACT_CHECKERS: FactChecker[] = [
  { name: "Boatos.org", domain: "boatos.org", description: "Banco de boatos já desmentidos", group: "fact_checker" },
  { name: "E-farsas", domain: "e-farsas.com", description: "Checagem de boatos que circulam na internet", group: "fact_checker" },
  { name: "Agência Pública", domain: "apublica.org", description: "Agência de jornalismo investigativo", group: "news_outlet" },
  { name: "Folha de S.Paulo", domain: "folha.uol.com.br", description: "Jornal diário", group: "news_outlet" },
  { name: "Veja", domain: "veja.abril.com.br", description: "Revista semanal de notícias", group: "news_outlet" },
  { name: "Agência Brasil", domain: "agenciabrasil.ebc.com.br", description: "Agência pública de notícias", group: "news_outlet" },
  { name: "Poder360", domain: "poder360.com.br", description: "Jornal digital de política", group: "news_outlet" },
];

// Agências dizem se algo é boato; jornais mostram se o fato foi noticiado
// Grupos já com os sites, calculados uma vez; grupo sem site fica de fora (não mostra título sem lista)
export const FACT_CHECKER_GROUPS = (
  [
    { key: "fact_checker", title: "Agências de checagem" },
    { key: "news_outlet", title: "Jornais e agências de notícias" },
  ] satisfies { key: FactCheckerGroup; title: string }[]
)
  .map((group) => ({ ...group, checkers: FACT_CHECKERS.filter((checker) => checker.group === group.key) }))
  .filter((group) => group.checkers.length > 0);

export function factCheckSearchUrl(domain: string, topic: string): string {
  const query = `site:${domain} ${topic.slice(0, SEARCH_QUERY_LENGTH)}`;
  return `https://www.google.com/search?q=${encodeURIComponent(query)}`;
}

// Fontes que o back-end consulta, para textos da interface (inclui a API do Google, que não tem link de busca)
const SEARCHED_SOURCES = [...FACT_CHECKERS.map((checker) => checker.name), "Google Fact Check Tools"];

export const searchedSourcesText = new Intl.ListFormat("pt-BR", { type: "conjunction" }).format(SEARCHED_SOURCES);
