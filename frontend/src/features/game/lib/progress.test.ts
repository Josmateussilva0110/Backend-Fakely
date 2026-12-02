import { describe, expect, it } from "vitest";
import { applyAnalysis, applyRead, INITIAL_GAME_STATE, levelFor, parseGameState } from "./progress";

describe("levelFor", () => {
  it("começa no nível 1 e sobe a cada faixa crescente de XP", () => {
    expect(levelFor(0)).toMatchObject({ level: 1, xpInLevel: 0, xpForNext: 100 });
    expect(levelFor(100)).toMatchObject({ level: 2, xpInLevel: 0, xpForNext: 150 });
    expect(levelFor(260)).toMatchObject({ level: 3, xpInLevel: 10, xpForNext: 200 });
  });
});

describe("applyAnalysis", () => {
  const now = new Date(2026, 11, 2, 12);

  it("dá XP da análise, bônus do dia e a primeira conquista", () => {
    const { state, events } = applyAnalysis(INITIAL_GAME_STATE, "bad", "text", now);
    expect(state).toMatchObject({ analyses: 1, bad: 1, texts: 1, streak: 1, xp: 30 + 30 });
    expect(state.achievements).toEqual(["a1"]);
    expect(events[0]).toEqual({ kind: "xp", amount: 30, reason: "pela análise" });
  });

  it("soma o bônus de link e continua a sequência de dias", () => {
    const yesterday = { ...INITIAL_GAME_STATE, lastDay: "2026-12-01", streak: 2, achievements: ["a1"] };
    const { state } = applyAnalysis(yesterday, "ok", "url", now);
    expect(state.streak).toBe(3);
    expect(state.links).toBe(1);
    expect(state.achievements).toContain("s3");
  });
});

describe("applyRead", () => {
  it("não dá XP duas vezes pela mesma leitura", () => {
    const first = applyRead(INITIAL_GAME_STATE, "ap").state;
    expect(applyRead(first, "ap").state).toBe(first);
  });
});

describe("parseGameState", () => {
  it("descarta valores adulterados", () => {
    expect(parseGameState({ xp: -5, analyses: "9", achievements: [1], lastDay: "2026-12-01" })).toMatchObject({
      xp: 0,
      analyses: 0,
      achievements: [],
      lastDay: "2026-12-01",
    });
    expect(parseGameState("lixo")).toBeNull();
  });
});
