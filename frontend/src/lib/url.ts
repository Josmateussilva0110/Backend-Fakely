/** Lê a URL ou devolve null. Em vez de URL.canParse, que não existe no Safari 16 (iOS 16) e quebraria a digitação. */
export function parseUrl(value: string): URL | null {
  try {
    return new URL(value);
  } catch {
    return null;
  }
}

/** Devolve a URL normalizada só quando é http(s); qualquer outro esquema (javascript:, data:) vira null. */
export function safeExternalUrl(value: string | null | undefined): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}

export function hostnameOf(value: string | null | undefined): string | null {
  const url = safeExternalUrl(value);
  return url ? new URL(url).hostname.replace(/^www\./, "") : null;
}
