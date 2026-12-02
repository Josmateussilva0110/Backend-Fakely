import { request, unwrap } from "../../../service/http";
import type { NewsAnalysis, NewsAnalysisCreate } from "../types";

export async function createAnalysis(payload: NewsAnalysisCreate): Promise<NewsAnalysis> {
  return unwrap(await request<NewsAnalysis>("/news-analyses", { method: "POST", body: payload }));
}

export async function getAnalysis(id: string, signal?: AbortSignal): Promise<NewsAnalysis> {
  return unwrap(await request<NewsAnalysis>(`/news-analyses/${encodeURIComponent(id)}`, { signal }));
}
