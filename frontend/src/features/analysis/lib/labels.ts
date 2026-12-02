import type { Classification, Confidence, EvidenceCategory, VerificationStatus } from "../types";

// Tom visual de cada classificação; os componentes mapeiam o tom para os tokens ok/mid/bad
export type Tone = "ok" | "mid" | "bad";

export const CLASSIFICATION_TONE: Record<Classification, Tone> = {
  likely_true: "ok",
  inconclusive: "mid",
  likely_false: "bad",
};

export const CLASSIFICATION_DESCRIPTION: Record<Classification, string> = {
  likely_true: "Publicações de fontes confiáveis sustentam a afirmação. Ainda assim, confira as referências.",
  inconclusive: "Não encontramos publicações suficientes para um veredito. Busque fontes primárias.",
  likely_false: "Publicações de fontes confiáveis contradizem a afirmação. Desconfie antes de compartilhar.",
};

// Quantos dos três segmentos do medidor de confiança ficam cheios
export const CONFIDENCE_LEVEL: Record<Confidence, number> = { low: 1, medium: 2, high: 3 };

export const CATEGORY_LABELS: Record<EvidenceCategory, string> = {
  official: "Fonte oficial",
  scientific: "Instituição científica",
  fact_checker: "Agência de checagem",
  news_outlet: "Veículo jornalístico",
  unknown: "Fonte não cadastrada",
};


export const STATUS_LABELS: Record<VerificationStatus, string> = {
  complete: "Todas as fontes consultadas responderam",
  partial: "Parte das fontes não respondeu",
  failed: "Nenhuma fonte respondeu",
  skipped: "A busca não foi executada",
};

// Consultas com valor padrão: se o back-end criar um valor novo, a tela mostra algo neutro em vez de quebrar
export const toneOf = (classification: Classification): Tone => CLASSIFICATION_TONE[classification] ?? "mid";
export const descriptionOf = (classification: Classification): string => CLASSIFICATION_DESCRIPTION[classification] ?? "";
export const confidenceLevel = (confidence: Confidence): number => CONFIDENCE_LEVEL[confidence] ?? 0;
export const categoryLabel = (category: EvidenceCategory): string => CATEGORY_LABELS[category] ?? CATEGORY_LABELS.unknown;
export const statusLabel = (status: VerificationStatus): string => STATUS_LABELS[status] ?? status;
