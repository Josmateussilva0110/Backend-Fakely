import { API_URL } from "../config/env";
import type { ApiErrorBody, ApiFieldError, ApiResponse } from "./types";

/** JSON só em requisições que enviam corpo: em GET, um Content-Type forçaria o preflight de CORS em toda leitura */
const MUTATION_HEADERS = { "Content-Type": "application/json" };

const NETWORK_ERROR_STATUS = 0;
const TOO_MANY_REQUESTS = 429;
const SERVICE_UNAVAILABLE = 503;

const NETWORK_ERROR_MESSAGE = "Não foi possível conectar ao servidor. Tente novamente.";
const TOO_MANY_REQUESTS_MESSAGE = "Muitas requisições em pouco tempo. Aguarde um minuto e tente novamente.";
// 503 sem corpo JSON (proxy, túnel, Cloud Run): o da API já vem com a mesma ideia no detail
const SERVICE_UNAVAILABLE_MESSAGE = "Muita gente analisando agora. Tente de novo em alguns segundos.";

type RequestOptions = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  params?: Record<string, string | number | boolean | undefined>;
  signal?: AbortSignal;
  /** Política de cache HTTP do fetch (ex.: "no-cache" revalida no servidor) */
  cache?: RequestCache;
};

/** Erro lançado por `unwrap`, para o React Query entrar no estado de erro. */
export class ApiError extends Error {
  readonly status: number;
  readonly errors: ApiFieldError[];

  constructor(status: number, message: string, errors: ApiFieldError[] = []) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errors = errors;
  }

  get isNetworkError(): boolean {
    return this.status === NETWORK_ERROR_STATUS;
  }
}

function buildUrl(endpoint: string, params?: RequestOptions["params"]): string {
  const path = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  const url = new URL(`${API_URL}${path}`, window.location.origin);

  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    }
  }

  return url.toString();
}

function isErrorBody(value: unknown): value is ApiErrorBody {
  return typeof value === "object" && value !== null && "detail" in value && typeof value.detail === "string";
}

/** Converte qualquer resposta da API no formato ApiResponse. */
export async function parseJsonResponse<T>(response: Response): Promise<ApiResponse<T>> {
  // Resposta sem corpo JSON (204, proxy, erro 502) vira null
  const payload: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const errorBody = isErrorBody(payload) ? payload : undefined;
    const errors = errorBody?.errors ?? [];
    // Em 422 a mensagem do campo é mais útil que o "Dados inválidos" geral
    const message =
      response.status === TOO_MANY_REQUESTS
        ? TOO_MANY_REQUESTS_MESSAGE
        : (errors[0]?.message ??
          errorBody?.detail ??
          (response.status === SERVICE_UNAVAILABLE ? SERVICE_UNAVAILABLE_MESSAGE : `Erro ${response.status}`));

    return { success: false, status: response.status, message, errors };
  }

  return { success: true, status: response.status, data: payload as T };
}

/** Única porta de entrada para a API do back-end: toda chamada passa por aqui. */
export async function request<T>(endpoint: string, options: RequestOptions = {}): Promise<ApiResponse<T>> {
  const { method = "GET", body, params, signal, cache } = options;

  try {
    const response = await fetch(buildUrl(endpoint, params), {
      method,
      // A API não usa cookie nem sessão: nada de credenciais saindo do navegador
      credentials: "omit",
      headers: body !== undefined ? MUTATION_HEADERS : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal,
      cache,
    });

    return await parseJsonResponse<T>(response);
  } catch (error) {
    // Cancelamento (troca de página, React Query) não é falha de conexão: repassa para quem cancelou
    if (signal?.aborted) throw error;
    return { success: false, status: NETWORK_ERROR_STATUS, message: NETWORK_ERROR_MESSAGE, errors: [] };
  }
}

/** Devolve os dados ou lança ApiError: é a ponte entre ApiResponse e o React Query, que espera exceção. */
export function unwrap<T>(response: ApiResponse<T>): T {
  if (response.success) return response.data;
  throw new ApiError(response.status, response.message, response.errors);
}
