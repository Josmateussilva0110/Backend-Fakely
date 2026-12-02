import { BOOKS, type Book } from "../data/books";

const DAY_MS = 86_400_000;
const DAYS_PER_WEEK = 7;
// Segunda-feira, 5 de janeiro de 1970: as semanas de leitura começam na segunda
const FIRST_MONDAY = Date.UTC(1970, 0, 5);
const UPCOMING_WEEKS = 3;

export type WeeklyPick = { book: Book; startedAt: Date; daysLeft: number; upcoming: Book[] };

export function weeklyPick(now = new Date(), books: Book[] = BOOKS): WeeklyPick {
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  const days = Math.floor((today - FIRST_MONDAY) / DAY_MS);
  const week = Math.floor(days / DAYS_PER_WEEK);
  return {
    book: books[week % books.length],
    startedAt: new Date(FIRST_MONDAY + week * DAYS_PER_WEEK * DAY_MS),
    daysLeft: DAYS_PER_WEEK - (days % DAYS_PER_WEEK),
    upcoming: Array.from({ length: UPCOMING_WEEKS }, (_, index) => books[(week + index + 1) % books.length]),
  };
}

/** Sorteia `count` livros diferentes; `random` é injetável para os testes. */
export function pickRandomBooks(count: number, random = Math.random, books: Book[] = BOOKS): Book[] {
  const pool = [...books];
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, count);
}
