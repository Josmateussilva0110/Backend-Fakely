import { z } from "zod/mini";
import { MAX_TEXT_LENGTH, MAX_URL_LENGTH, MIN_TEXT_LENGTH } from "../../../config/constants";
import type { NewsAnalysisCreate } from "../types";

export type InputMode = "text" | "url";

// Validação de UX; a regra que vale é a do back-end (NewsForm em app/schemas/news/form.py).
// zod/mini em vez do zod completo: a home carrega este arquivo e o pacote inteiro pesaria no bundle inicial
const textSchema = z.string().check(
  z.trim(),
  z.minLength(MIN_TEXT_LENGTH, `Digite ao menos ${MIN_TEXT_LENGTH} caracteres para analisar`),
  z.maxLength(MAX_TEXT_LENGTH, `O texto passa do limite de ${MAX_TEXT_LENGTH.toLocaleString("pt-BR")} caracteres`),
);

const urlSchema = z.string().check(
  z.trim(),
  z.maxLength(MAX_URL_LENGTH, "Link longo demais"),
  z.refine((value) => /^https?:\/\//i.test(value) && URL.canParse(value), {
    error: "Informe um link válido, começando com http:// ou https://",
  }),
);

export function parseAnalysisInput(mode: InputMode, value: string): { data: NewsAnalysisCreate } | { error: string } {
  const result = (mode === "text" ? textSchema : urlSchema).safeParse(value);
  if (!result.success) return { error: result.error.issues[0]?.message ?? "Entrada inválida" };
  return { data: mode === "text" ? { text: result.data } : { url: result.data } };
}
