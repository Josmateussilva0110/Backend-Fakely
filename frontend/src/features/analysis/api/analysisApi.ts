import { request } from "../../../service/http";
import type { NewsAnalysis, NewsAnalysisCreate } from "../types";

export function createAnalysis(payload: NewsAnalysisCreate): Promise<NewsAnalysis> {
  return request<NewsAnalysis>("/news-analyses", { method: "POST", body: JSON.stringify(payload) });
}

export function getAnalysis(id: string): Promise<NewsAnalysis> {
  return request<NewsAnalysis>(`/news-analyses/${encodeURIComponent(id)}`);
}
