export const analysisKeys = {
  all: ["news-analyses"] as const,
  detail: (id: string) => [...analysisKeys.all, "detail", id] as const,
};
