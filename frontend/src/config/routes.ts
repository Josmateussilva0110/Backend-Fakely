// Caminhos e âncoras num só lugar: renomear aqui atualiza o router, o menu e os links
export const ROUTES = {
  home: "/",
  analysis: (id: string) => `/analises/${encodeURIComponent(id)}`,
  analysisPattern: "analises/:id",
  readings: "/leituras",
  achievements: "/conquistas",
} as const;

export const HOME_SECTIONS = {
  howItWorks: "como-funciona",
  faq: "perguntas",
  history: "historico",
} as const;
