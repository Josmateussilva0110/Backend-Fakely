import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, request, unwrap } from "./http";

const fetchMock = vi.fn();

function jsonResponse(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

beforeEach(() => {
  vi.stubGlobal("window", { location: { origin: "http://localhost:5173" } });
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

describe("request", () => {
  it("monta a URL com a base da API e os parâmetros definidos", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, { items: [] }));
    await request("news-analyses", { params: { page: 2, classification: undefined, order_by: "-analyzed_at" } });
    expect(fetchMock.mock.calls[0][0]).toBe("http://localhost:8000/api/v1/news-analyses?page=2&order_by=-analyzed_at");
  });

  it("GET vai sem cabeçalhos e sem credenciais", async () => {
    fetchMock.mockResolvedValue(jsonResponse(200, {}));
    await request("/news-analyses/abc");
    expect(fetchMock.mock.calls[0][1]).toMatchObject({ method: "GET", headers: undefined, credentials: "omit" });
  });

  it("POST envia o corpo em JSON e devolve os dados", async () => {
    fetchMock.mockResolvedValue(jsonResponse(201, { id: "abc" }));
    const response = await request<{ id: string }>("/news-analyses", { method: "POST", body: { text: "oi" } });
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: "POST",
      body: '{"text":"oi"}',
      headers: { "Content-Type": "application/json" },
    });
    expect(response).toEqual({ success: true, status: 201, data: { id: "abc" } });
  });

  it("erro 422 usa a mensagem do campo", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(422, { detail: "Dados inválidos.", errors: [{ field: "text", message: "O texto da notícia não pode estar vazio." }] }),
    );
    const response = await request("/news-analyses", { method: "POST", body: { text: " " } });
    expect(response).toMatchObject({ success: false, status: 422, message: "O texto da notícia não pode estar vazio." });
  });

  it("erro sem lista de campos usa o detail, e resposta sem JSON usa o status", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(404, { detail: "Análise não encontrada." }));
    expect(await request("/news-analyses/x")).toMatchObject({ success: false, message: "Análise não encontrada." });
    fetchMock.mockResolvedValueOnce(new Response("Bad Gateway", { status: 502 }));
    expect(await request("/news-analyses/x")).toMatchObject({ success: false, status: 502, message: "Erro 502" });
  });

  it("429 ganha mensagem própria", async () => {
    fetchMock.mockResolvedValue(jsonResponse(429, { detail: "Rate limit exceeded" }));
    expect(await request("/news-analyses", { method: "POST", body: {} })).toMatchObject({
      status: 429,
      message: "Muitas requisições em pouco tempo. Aguarde um minuto e tente novamente.",
    });
  });

  it("503 sem corpo JSON (proxy, túnel) ganha mensagem própria; com detail, vale o da API", async () => {
    fetchMock.mockResolvedValueOnce(new Response("Service Unavailable", { status: 503 }));
    expect(await request("/news-analyses", { method: "POST", body: {} })).toMatchObject({
      status: 503,
      message: "Muita gente analisando agora. Tente de novo em alguns segundos.",
    });
    fetchMock.mockResolvedValueOnce(jsonResponse(503, { detail: "Fila cheia." }));
    expect(await request("/news-analyses", { method: "POST", body: {} })).toMatchObject({ message: "Fila cheia." });
  });

  it("falha de conexão vira status 0 sem lançar exceção", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
    expect(await request("/news-analyses/x")).toMatchObject({ success: false, status: 0 });
  });

  it("cancelamento é repassado para quem cancelou", async () => {
    const controller = new AbortController();
    controller.abort();
    fetchMock.mockRejectedValue(new DOMException("Aborted", "AbortError"));
    await expect(request("/news-analyses/x", { signal: controller.signal })).rejects.toThrow("Aborted");
  });
});

describe("unwrap", () => {
  it("devolve os dados ou lança ApiError com status e mensagem", () => {
    expect(unwrap({ success: true, status: 200, data: 1 })).toBe(1);
    const failure = { success: false as const, status: 0, message: "sem conexão", errors: [] };
    expect(() => unwrap(failure)).toThrow(ApiError);
    try {
      unwrap(failure);
    } catch (error) {
      expect(error).toMatchObject({ status: 0, message: "sem conexão", isNetworkError: true });
    }
  });
});
