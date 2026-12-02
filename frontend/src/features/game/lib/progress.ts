import type { Tone } from "../../analysis/lib/labels";
import type { InputMode } from "../../analysis/schemas/analysisForm";
import { ACHIEVEMENTS } from "./achievements";

export type GameState = {
  analyses: number;
  ok: number;
  mid: number;
  bad: number;
  links: number;
  texts: number;
  xp: number;
  achievements: string[];
  lastDay: string;
  streak: number;
  readBooks: string[];
};

export type GameEvent =
  | { kind: "xp"; amount: number; reason: string }
  | { kind: "achievement"; title: string; xp: number }
  | { kind: "level"; level: number };

export const INITIAL_GAME_STATE: GameState = {
  analyses: 0, ok: 0, mid: 0, bad: 0, links: 0, texts: 0, xp: 0,
  achievements: [], lastDay: "", streak: 0, readBooks: [],
};

export const XP_RULES = {
  analysis: 20,
  linkBonus: 10,
  dailyBonus: 10,
  read: 15,
  firstLevelXp: 100,
  levelStep: 50,
} as const;

export const LEVEL_TITLES = ["Iniciante", "Curioso", "Investigador", "Detetive", "Analista", "Cético mestre", "Guardião da verdade"];

export type LevelInfo = { level: number; title: string; xpInLevel: number; xpForNext: number };

/** Cada nível pede 50 XP a mais que o anterior, começando em 100. */
export function levelFor(xp: number): LevelInfo {
  let level = 1;
  let remaining = xp;
  let needed: number = XP_RULES.firstLevelXp;
  while (remaining >= needed) {
    remaining -= needed;
    level += 1;
    needed = XP_RULES.firstLevelXp + (level - 1) * XP_RULES.levelStep;
  }
  return { level, title: LEVEL_TITLES[Math.min(level - 1, LEVEL_TITLES.length - 1)], xpInLevel: remaining, xpForNext: needed };
}

function unlockAchievements(state: GameState, events: GameEvent[]): GameState {
  let next = state;
  for (const achievement of ACHIEVEMENTS) {
    if (next.achievements.includes(achievement.id) || achievement.progress(next) < achievement.goal) continue;
    next = { ...next, achievements: [...next.achievements, achievement.id], xp: next.xp + achievement.xp };
    events.push({ kind: "achievement", title: achievement.title, xp: achievement.xp });
  }
  return next;
}

function withLevelEvent(before: GameState, after: GameState, events: GameEvent[]) {
  const levelAfter = levelFor(after.xp).level;
  if (levelAfter > levelFor(before.xp).level) events.push({ kind: "level", level: levelAfter });
}

/** Dias como "AAAA-MM-DD" no fuso local, para a sequência de dias seguidos. */
export function localDay(offsetDays = 0, now = new Date()): string {
  const day = new Date(now);
  day.setDate(day.getDate() + offsetDays);
  return day.toLocaleDateString("sv");
}

export function applyAnalysis(state: GameState, tone: Tone, mode: InputMode, now = new Date()) {
  const events: GameEvent[] = [];
  const today = localDay(0, now);
  const firstToday = state.lastDay !== today;
  const gained = XP_RULES.analysis + (mode === "url" ? XP_RULES.linkBonus : 0) + (firstToday ? XP_RULES.dailyBonus : 0);

  let next: GameState = {
    ...state,
    analyses: state.analyses + 1,
    [tone]: state[tone] + 1,
    links: state.links + (mode === "url" ? 1 : 0),
    texts: state.texts + (mode === "text" ? 1 : 0),
    streak: firstToday ? (state.lastDay === localDay(-1, now) ? state.streak + 1 : 1) : state.streak,
    lastDay: today,
    xp: state.xp + gained,
  };
  events.push({ kind: "xp", amount: gained, reason: "pela análise" });
  next = unlockAchievements(next, events);
  withLevelEvent(state, next, events);
  return { state: next, events };
}

export function applyRead(state: GameState, bookId: string) {
  const events: GameEvent[] = [];
  if (state.readBooks.includes(bookId)) return { state, events };
  let next: GameState = { ...state, readBooks: [...state.readBooks, bookId], xp: state.xp + XP_RULES.read };
  events.push({ kind: "xp", amount: XP_RULES.read, reason: "pela leitura" });
  next = unlockAchievements(next, events);
  withLevelEvent(state, next, events);
  return { state: next, events };
}

const isCount = (value: unknown): value is number => typeof value === "number" && Number.isInteger(value) && value >= 0;
const isStringList = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === "string");

/** Lê o estado salvo; campos inválidos voltam ao valor inicial. */
export function parseGameState(raw: unknown): GameState | null {
  if (typeof raw !== "object" || raw === null) return null;
  const data: Record<string, unknown> = { ...raw };
  const state = { ...INITIAL_GAME_STATE };
  for (const key of ["analyses", "ok", "mid", "bad", "links", "texts", "xp", "streak"] as const) {
    const value = data[key];
    if (isCount(value)) state[key] = value;
  }
  if (isStringList(data.achievements)) state.achievements = data.achievements;
  if (isStringList(data.readBooks)) state.readBooks = data.readBooks;
  if (typeof data.lastDay === "string") state.lastDay = data.lastDay;
  return state;
}
