import { ApiError } from "../../../service/http";

const NOT_FOUND = 404;

/** Mensagem para a pessoa a partir de um erro: a de request() já vem pronta, só o 404 ganha texto da feature. */
export function analysisErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.status === NOT_FOUND ? "Não encontramos essa análise" : error.message;
  return "Algo deu errado. Tente de novo";
}

export function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === NOT_FOUND;
}
