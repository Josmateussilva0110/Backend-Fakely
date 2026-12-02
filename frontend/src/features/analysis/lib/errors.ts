import { ApiError, NetworkError } from "../../../service/http";

const TOO_MANY_REQUESTS = 429;
const NOT_FOUND = 404;

/** Mensagem para a pessoa a partir de um erro da API; erros 422 trazem a mensagem do campo. */
export function analysisErrorMessage(error: unknown): string {
  if (error instanceof NetworkError) return error.message;
  if (error instanceof ApiError) {
    if (error.status === TOO_MANY_REQUESTS) return "Muitas análises em pouco tempo. Aguarde um minuto e tente de novo";
    if (error.status === NOT_FOUND) return "Não encontramos essa análise";
    const fieldMessage = error.body?.errors?.[0]?.message;
    return fieldMessage || error.message;
  }
  return "Algo deu errado. Tente de novo";
}

export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === NOT_FOUND;
}
