import { QueryClient } from "@tanstack/react-query";
import { DEFAULT_STALE_TIME } from "../config/constants";
import { ApiError } from "../service/http";

const MAX_RETRIES = 2;

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: DEFAULT_STALE_TIME,
      refetchOnWindowFocus: false,
      // Erro 4xx não melhora repetindo; só falhas de rede e 5xx tentam de novo
      retry: (failureCount, error) =>
        failureCount < MAX_RETRIES && !(error instanceof ApiError && !error.isNetworkError && error.status < 500),
    },
    mutations: { retry: false },
  },
});
