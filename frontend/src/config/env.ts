const DEV_API_URL = "http://localhost:8000/api/v1";

function resolveApiUrl(): string {
  const configured = import.meta.env.VITE_API_URL;
  if (import.meta.env.DEV) return configured || DEV_API_URL;
  // Em produção, sem fallback: o texto do usuário nunca pode ir para um destino errado ou sem TLS
  if (!configured) throw new Error("VITE_API_URL não definida no build de produção");
  const { protocol, hostname } = new URL(configured);
  const local = hostname === "localhost" || hostname === "127.0.0.1";
  if (protocol !== "https:" && !local) throw new Error("VITE_API_URL precisa usar https em produção");
  return configured;
}

// Sem barra no final, para montar caminhos como `${API_URL}/news-analyses`
export const API_URL = resolveApiUrl().replace(/\/+$/, "");
