import { describe, expect, it } from "vitest";
import { nextAchievement, pendingAchievements } from "./achievements";
import { INITIAL_GAME_STATE } from "./progress";

describe("pendingAchievements", () => {
  it("ordena da conquista mais perto da meta para a mais longe e tira as concluídas", () => {
    const state = { ...INITIAL_GAME_STATE, analyses: 4, achievements: ["a1", "a3"] };
    const pending = pendingAchievements(state);
    expect(pending.some((item) => item.achievement.id === "a1")).toBe(false);
    // 4 de 5 análises (80%) vem antes de 4 de 10 (40%)
    expect(pending[0]).toMatchObject({ achievement: { id: "a5" }, progress: 4, ratio: 0.8 });
    expect(pending.findIndex((item) => item.achievement.id === "a5")).toBeLessThan(
      pending.findIndex((item) => item.achievement.id === "a10"),
    );
  });

  it("no começo, a próxima é a de meta menor", () => {
    expect(nextAchievement(INITIAL_GAME_STATE)?.achievement.id).toBe("a1");
  });
});
