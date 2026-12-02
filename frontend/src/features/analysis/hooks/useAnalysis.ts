import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ANALYSIS_GC_TIME, ANALYSIS_STALE_TIME } from "../../../config/constants";
import { createAnalysis, getAnalysis } from "../api/analysisApi";
import { analysisKeys } from "../api/analysisKeys";

export function useAnalysis(id: string | null) {
  return useQuery({
    queryKey: analysisKeys.detail(id ?? ""),
    queryFn: () => getAnalysis(id ?? ""),
    enabled: id !== null,
    staleTime: ANALYSIS_STALE_TIME,
    gcTime: ANALYSIS_GC_TIME,
  });
}

export function useCreateAnalysis() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createAnalysis,
    // A página de resultado já abre com os dados, sem buscar de novo
    onSuccess: (analysis) => queryClient.setQueryData(analysisKeys.detail(analysis.id), analysis),
  });
}
