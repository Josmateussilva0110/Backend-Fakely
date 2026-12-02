import { describe, expect, it } from "vitest";
import { parseAnalysisInput } from "./analysisForm";

describe("parseAnalysisInput", () => {
  it("aceita texto e remove espaços das pontas", () => {
    expect(parseAnalysisInput("text", "  Vacina contém chip de controle  ")).toEqual({
      data: { text: "Vacina contém chip de controle" },
    });
  });

  it("recusa texto curto demais", () => {
    expect(parseAnalysisInput("text", "oi")).toEqual({ error: "Digite ao menos 10 caracteres para analisar" });
  });

  it("aceita só links http(s)", () => {
    expect(parseAnalysisInput("url", "https://g1.globo.com/noticia")).toEqual({ data: { url: "https://g1.globo.com/noticia" } });
    expect(parseAnalysisInput("url", "javascript:alert(1)")).toHaveProperty("error");
    expect(parseAnalysisInput("url", "g1.globo.com")).toHaveProperty("error");
  });
});
