import { describe, expect, it } from "vitest";
import { BOOKS } from "../data/books";
import { pickRandomBooks, weeklyPick } from "./weeklyPick";

describe("weeklyPick", () => {
  it("mantém o mesmo livro de segunda a domingo", () => {
    const monday = weeklyPick(new Date(2026, 10, 30));
    const sunday = weeklyPick(new Date(2026, 11, 6));
    expect(sunday.book.id).toBe(monday.book.id);
    expect(monday.daysLeft).toBe(7);
    expect(sunday.daysLeft).toBe(1);
  });

  it("troca na segunda seguinte e anuncia os próximos", () => {
    const thisWeek = weeklyPick(new Date(2026, 10, 30));
    const nextWeek = weeklyPick(new Date(2026, 11, 7));
    expect(nextWeek.book.id).toBe(thisWeek.upcoming[0].id);
    expect(thisWeek.upcoming).toHaveLength(3);
  });
});

describe("pickRandomBooks", () => {
  it("devolve livros sem repetir", () => {
    const picked = pickRandomBooks(3, () => 0.5);
    expect(new Set(picked.map((book) => book.id)).size).toBe(3);
    expect(BOOKS).toEqual(expect.arrayContaining(picked));
  });
});
