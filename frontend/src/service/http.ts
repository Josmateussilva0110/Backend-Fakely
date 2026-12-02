import { API_URL } from "../config/env";
import type { ErrorResponse } from "../features/analysis/types";

export class ApiError extends Error {
  readonly status: number;
  readonly body: ErrorResponse | null;

  constructor(status: number, body: ErrorResponse | null) {
    super(body?.detail || `Erro inesperado (HTTP ${status})`);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

// Falha antes de chegar uma resposta: API fora do ar, sem internet ou origem fora de CORS_ORIGINS
export class NetworkError extends Error {
  constructor() {
    super("Não foi possível falar com o servidor. Verifique sua conexão e tente de novo");
    this.name = "NetworkError";
  }
}

function isErrorResponse(value: unknown): value is ErrorResponse {
  return typeof value === "object" && value !== null && typeof (value as ErrorResponse).detail === "string";
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...(init.body ? { "Content-Type": "application/json" } : {}), ...init.headers },
    });
  } catch {
    throw new NetworkError();
  }

  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // Resposta sem corpo JSON (proxy, erro 502)
  }

  if (!response.ok) throw new ApiError(response.status, isErrorResponse(body) ? body : null);
  return body as T;
}
