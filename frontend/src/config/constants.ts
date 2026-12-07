// Limites alinhados ao back-end: max_text_length (app/core/config.py) e URL_MAX_LENGTH (app/models/news_model.py)
export const MAX_TEXT_LENGTH = 100_000;
export const MAX_URL_LENGTH = 2048;
// Abaixo disso o back-end não consegue extrair uma afirmação útil
export const MIN_TEXT_LENGTH = 10;

// Formato do identificador público da análise (secrets.token_urlsafe, PublicId em app/controllers/news_analysis_controller.py)
export const PUBLIC_ID_PATTERN = /^[A-Za-z0-9_-]{1,32}$/;

export const HISTORY_LIMIT = 8;
export const HISTORY_EXCERPT_LENGTH = 90;
export const SEARCH_QUERY_LENGTH = 80;
export const READING_SUGGESTIONS = 3;

// Etapas da tela de carregamento: avançam por tempo enquanto a API trabalha
// Duração de cada etapa antes da última; a última fica ativa até a resposta (a API leva até ~20 s)
export const ANALYSIS_STEP_DURATIONS_MS = [1500, 2500, 6000, 6000];
// Ritmo da barra: chega a ~63% do teto em τ e continua andando devagar depois
export const ANALYSIS_PROGRESS_TAU_MS = 8000;
export const ANALYSIS_TICK_MS = 400;
export const TOAST_DURATION_MS = 3600;
// Aviso com "Desfazer": tempo para ler, decidir e tocar no botão
export const UNDO_TOAST_DURATION_MS = 6000;
export const TOAST_STAGGER_MS = 700;
// Saída do aviso (resposta do sistema, mais curta que a entrada); o Toaster passa o valor ao CSS em --toast-exit
export const TOAST_EXIT_MS = 200;
export const COPY_FEEDBACK_MS = 1800;

// Análises não mudam depois de criadas: o detalhe pode ficar no cache para sempre
export const ANALYSIS_STALE_TIME = Infinity;
export const ANALYSIS_GC_TIME = 30 * 60_000;
export const DEFAULT_STALE_TIME = 60_000;

export const STORAGE_KEYS = {
  // Repetida em public/theme.js, que roda antes do React: mude nos dois lugares
  theme: "fakely:theme",
  history: "fakely:history",
  game: "fakely:game",
  savedBooks: "fakely:saved-books",
  // sessionStorage: texto ainda não enviado
  draft: "fakely:draft",
} as const;
