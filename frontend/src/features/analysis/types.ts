// Espelho dos schemas de app/schemas/news_analysis/response.py e app/schemas/common.py.
// Se o back-end mudar um campo, mude aqui também.

export type Classification = "likely_true" | "likely_false" | "inconclusive";
export type Confidence = "high" | "medium" | "low";
export type VerificationStatus = "complete" | "partial" | "failed" | "skipped";
export type Intent = "claim" | "yes_no_question" | "open_question" | "multiple_claims" | "prediction" | "opinion";
export type EvidenceCategory = "official" | "scientific" | "fact_checker" | "news_outlet" | "unknown";
export type SourceCategory = Exclude<EvidenceCategory, "unknown">;
export type Verdict = "true" | "false";

export type NewsReference = {
  id: number;
  title: string | null;
  url: string | null;
  source: string | null;
  published_at: string | null;
};

export type ResultSummary = {
  classification: Classification;
  label: string;
  confidence: Confidence | null;
  confidence_label: string | null;
};

export type Result = ResultSummary & {
  justification: string;
  supporting_sources: number;
  contradicting_sources: number;
};

export type Evidence = {
  position: number;
  source_name: string;
  category: EvidenceCategory;
  title: string;
  url: string;
  excerpt: string;
  published_at: string | null;
  accessed_at: string;
  verdict: Verdict | null;
  rating: string | null;
  independent: boolean;
  scores: { relevance: number; entailment: number | null };
};

export type SourceAssessment = {
  domain: string;
  recognized: boolean;
  name: string | null;
  category: SourceCategory | null;
};

export type Warnings = {
  limitations: string[];
  style_indicators: string[];
  source_assessment: SourceAssessment | null;
};

export type Verification = {
  status: VerificationStatus;
  sources_checked: string[];
  sources_failed: string[];
  keywords: string[];
  method: string;
  model_version: string;
};

export type NewsAnalysisSummary = {
  // Identificador público aleatório; o id numérico do banco não sai da API
  id: string;
  analyzed_at: string;
  news: NewsReference;
  claim: string | null;
  intent: Intent | null;
  intent_label: string | null;
  result: ResultSummary;
};

export type NewsAnalysis = Omit<NewsAnalysisSummary, "result"> & {
  result: Result;
  evidences: { supporting: Evidence[]; contradicting: Evidence[] };
  warnings: Warnings;
  verification: Verification;
  disclaimer: string;
};

export type NewsAnalysisCreate = { text: string } | { url: string };

export type ErrorResponse = {
  detail: string;
  errors?: { field: string; message: string }[];
};
