import { MAX_TEXT_LENGTH, MAX_URL_LENGTH, STORAGE_KEYS } from "../../../config/constants";
import type { InputMode } from "../schemas/analysisForm";

export type Draft = { mode: InputMode; text: string; url: string };

export const EMPTY_DRAFT: Draft = { mode: "text", text: "", url: "" };

// Rascunho na sessionStorage: sobrevive a recarregar a página, a um erro da API ou a sair antes de enviar,
// e some ao fechar a aba ou depois de uma análise bem-sucedida (HomePage)
// (efeito Zeigarnik e lei de Murphy: o texto colado não se perde por um toque errado)
export function readDraft(): Draft {
  try {
    const raw: unknown = JSON.parse(sessionStorage.getItem(STORAGE_KEYS.draft) ?? "null");
    if (typeof raw !== "object" || raw === null) return EMPTY_DRAFT;
    const draft: Partial<Record<keyof Draft, unknown>> = raw;
    if ((draft.mode !== "text" && draft.mode !== "url") || typeof draft.text !== "string" || typeof draft.url !== "string") {
      return EMPTY_DRAFT;
    }
    return limited({ mode: draft.mode, text: draft.text, url: draft.url });
  } catch {
    return EMPTY_DRAFT;
  }
}

export function saveDraft(draft: Draft) {
  try {
    if (!draft.text && !draft.url) sessionStorage.removeItem(STORAGE_KEYS.draft);
    else sessionStorage.setItem(STORAGE_KEYS.draft, JSON.stringify(limited(draft)));
  } catch {
    // Sem armazenamento (modo privado), o rascunho vale só enquanto a página está aberta
  }
}

// Nunca guarda nem devolve mais do que o formulário aceita
function limited(draft: Draft): Draft {
  return { mode: draft.mode, text: draft.text.slice(0, MAX_TEXT_LENGTH), url: draft.url.slice(0, MAX_URL_LENGTH) };
}

export function clearDraft() {
  saveDraft(EMPTY_DRAFT);
}
