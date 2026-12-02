// Formato de erro da API (ErrorResponse em app/schemas/common.py)
export type ApiErrorBody = {
  detail: string;
  errors?: { field: string; message: string }[];
};

export type ApiFieldError = NonNullable<ApiErrorBody["errors"]>[number];

/** Resultado de toda chamada à API: nunca lança exceção, quem chama decide o que fazer com a falha. */
export type ApiResponse<T> =
  | { success: true; status: number; data: T }
  | {
      success: false;
      // 0 quando nem chegou resposta (servidor fora do ar, sem internet, origem fora de CORS_ORIGINS)
      status: number;
      message: string;
      errors: ApiFieldError[];
    };
