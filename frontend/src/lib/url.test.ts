import { describe, expect, it } from "vitest";
import { hostnameOf, safeExternalUrl } from "./url";

describe("safeExternalUrl", () => {
  it("mantém links http(s)", () => {
    expect(safeExternalUrl("https://aosfatos.org/x")).toBe("https://aosfatos.org/x");
  });

  it("descarta esquemas perigosos e lixo", () => {
    expect(safeExternalUrl("javascript:alert(1)")).toBeNull();
    expect(safeExternalUrl("data:text/html,<b>")).toBeNull();
    expect(safeExternalUrl("não é url")).toBeNull();
    expect(safeExternalUrl(null)).toBeNull();
  });

  it("extrai o domínio sem www", () => {
    expect(hostnameOf("https://www.bbc.com/news")).toBe("bbc.com");
  });
});
