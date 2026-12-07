import { HISTORY_EXCERPT_LENGTH, HISTORY_LIMIT, PUBLIC_ID_PATTERN, STORAGE_KEYS } from "../../../config/constants";
import { truncate } from "../../../lib/format";
import { createPersistentStore, usePersistentStore } from "../../../lib/persistentStore";
import type { Classification, NewsAnalysis } from "../types";

export type HistoryEntry = {
  id: string;
  classification: Classification;
  label: string;
  excerpt: string;
  analyzedAt: string;
};

const CLASSIFICATIONS: Classification[] = ["likely_true", "likely_false", "inconclusive"];

function isEntry(value: unknown): value is HistoryEntry {
  if (typeof value !== "object" || value === null) return false;
  const entry: Partial<Record<keyof HistoryEntry, unknown>> = value;
  return (
    // Entradas antigas com id numérico são descartadas: esse id não abre mais a análise
    typeof entry.id === "string" &&
    PUBLIC_ID_PATTERN.test(entry.id) &&
    CLASSIFICATIONS.some((item) => item === entry.classification) &&
    typeof entry.label === "string" &&
    typeof entry.excerpt === "string" &&
    typeof entry.analyzedAt === "string"
  );
}

// O histórico guarda só o id e um resumo; o resultado completo vem da API ao abrir
const historyStore = createPersistentStore<HistoryEntry[]>(STORAGE_KEYS.history, [], (raw) =>
  Array.isArray(raw) ? raw.filter(isEntry).slice(0, HISTORY_LIMIT) : null,
);

export function historyExcerpt(analysis: NewsAnalysis): string {
  const text = analysis.claim || analysis.news.title || analysis.news.url || "Análise sem título";
  return truncate(text, HISTORY_EXCERPT_LENGTH);
}

export function addToHistory(analysis: NewsAnalysis) {
  const entry: HistoryEntry = {
    id: analysis.id,
    classification: analysis.result.classification,
    label: analysis.result.label,
    excerpt: historyExcerpt(analysis),
    analyzedAt: analysis.analyzed_at,
  };
  historyStore.set((current) => [entry, ...current.filter((item) => item.id !== entry.id)].slice(0, HISTORY_LIMIT));
}

/** Apaga e devolve o que havia, para o "Desfazer" poder restaurar. */
export function clearHistory(): HistoryEntry[] {
  const previous = historyStore.get();
  historyStore.set([]);
  return previous;
}

export function restoreHistory(entries: HistoryEntry[]) {
  historyStore.set(entries);
}

export function useHistory() {
  return usePersistentStore(historyStore);
}
