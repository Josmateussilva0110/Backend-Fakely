import { describe, expect, it } from "vitest";
import { parseAnalysisInput } from "./analysisForm";

describe("parseAnalysisInput", () => {
  it("aceita texto e remove espaços das pontas", () => {
    expect(parseAnalysisInput("text", "  Vacina contém chip de controle  ")).toEqual({
      data: { text: "Vacina contém chip de controle" },
      mode: "text",
    });
  });

  it("recusa texto curto demais", () => {
    expect(parseAnalysisInput("text", "oi")).toEqual({ error: "Digite ao menos 10 caracteres para analisar" });
  });

  it("aceita só links http(s)", () => {
    expect(parseAnalysisInput("url", "https://g1.globo.com/noticia")).toEqual({
      data: { url: "https://g1.globo.com/noticia" },
      mode: "url",
    });
    expect(parseAnalysisInput("url", "javascript:alert(1)")).toHaveProperty("error");
    expect(parseAnalysisInput("url", "ftp://g1.globo.com/x")).toHaveProperty("error");
  });

  it("completa o https:// de um link colado sem ele (lei de Postel)", () => {
    expect(parseAnalysisInput("url", " g1.globo.com/noticia ")).toEqual({
      data: { url: "https://g1.globo.com/noticia" },
      mode: "url",
    });
    expect(parseAnalysisInput("url", "não é link")).toHaveProperty("error");
    // Usuário embutido esconde o domínio real (g1.globo.com@golpe.com vai para golpe.com)
    expect(parseAnalysisInput("url", "https://g1.globo.com@golpe.com/x")).toHaveProperty("error");
  });

  it("link colado no campo de texto é analisado como link (lei de Tesler)", () => {
    expect(parseAnalysisInput("text", "https://www.bbc.com/portuguese/x")).toEqual({
      data: { url: "https://www.bbc.com/portuguese/x" },
      mode: "url",
    });
    // Texto que só contém números com ponto continua sendo texto
    expect(parseAnalysisInput("text", "O dólar chegou a R$ 6.10 hoje")).toEqual({
      data: { text: "O dólar chegou a R$ 6.10 hoje" },
      mode: "text",
    });
  });
});
