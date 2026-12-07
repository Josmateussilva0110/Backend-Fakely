import { z } from "zod/mini";
import { MAX_TEXT_LENGTH, MAX_URL_LENGTH, MIN_TEXT_LENGTH } from "../../../config/constants";
import { parseUrl } from "../../../lib/url";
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
  z.refine((value) => /^https?:\/\//i.test(value) && parseUrl(value) !== null, {
    error: "Informe um link válido, começando com http:// ou https://",
  }),
  // "g1.globo.com@golpe.com" leva para golpe.com: o domínio real fica escondido depois do @
  z.refine((value) => !hasCredentials(parseUrl(value)), {
    error: "Link com usuário embutido (antes de @) não é aceito",
  }),
);

// Domínio com extensão de letras (g1.globo.com, bit.ly): distingue um link de "covid.19" ou "R$ 5.000"
const HOSTNAME_PATTERN = /^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$/i;

/**
 * Lei de Postel: aceita o link como as pessoas colam ("g1.globo.com/x", "www.site.com") e completa o https://.
 * Devolve null se o valor não for um link de uma palavra só; outros esquemas (javascript:, ftp:) nunca passam.
 */
export function normalizeUrl(value: string): string | null {
  const trimmed = value.trim();
  if (!trimmed || /\s/.test(trimmed)) return null;
  const hasScheme = /^[a-z][a-z0-9+.-]*:/i.test(trimmed);
  if (hasScheme && !/^https?:\/\//i.test(trimmed)) return null;
  const candidate = hasScheme ? trimmed : `https://${trimmed}`;
  const parsed = parseUrl(candidate);
  // "g1.globo.com@golpe.com" leva para golpe.com: link com usuário embutido não é tratado como link
  if (parsed === null || hasCredentials(parsed)) return null;
  return HOSTNAME_PATTERN.test(parsed.hostname) ? candidate : null;
}

function hasCredentials(url: URL | null): boolean {
  return url !== null && Boolean(url.username || url.password);
}

export type ParsedInput = { data: NewsAnalysisCreate; mode: InputMode } | { error: string };

export function parseAnalysisInput(mode: InputMode, value: string): ParsedInput {
  // Lei de Tesler: um link colado no campo de texto é analisado como link, sem a pessoa trocar de aba
  const url = normalizeUrl(value);
  if (url !== null) {
    const result = urlSchema.safeParse(url);
    if (!result.success) return { error: result.error.issues[0]?.message ?? "Entrada inválida" };
    return { data: { url: result.data }, mode: "url" };
  }
  const result = (mode === "text" ? textSchema : urlSchema).safeParse(value);
  if (!result.success) return { error: result.error.issues[0]?.message ?? "Entrada inválida" };
  return mode === "text" ? { data: { text: result.data }, mode } : { data: { url: result.data }, mode };
}
