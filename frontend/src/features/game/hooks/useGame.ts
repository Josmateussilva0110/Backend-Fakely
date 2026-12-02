import { STORAGE_KEYS, TOAST_STAGGER_MS } from "../../../config/constants";
import { createPersistentStore, usePersistentStore } from "../../../lib/persistentStore";
import { showToast } from "../../../components/ui/toastStore";
import type { Tone } from "../../analysis/lib/labels";
import type { InputMode } from "../../analysis/schemas/analysisForm";
import { applyAnalysis, applyRead, INITIAL_GAME_STATE, parseGameState, type GameEvent, type GameState } from "../lib/progress";

const gameStore = createPersistentStore<GameState>(STORAGE_KEYS.game, INITIAL_GAME_STATE, parseGameState);

function eventMessage(event: GameEvent): string {
  if (event.kind === "xp") return `+${event.amount} XP ${event.reason}`;
  if (event.kind === "achievement") return `Conquista: ${event.title} (+${event.xp} XP)`;
  return `Você chegou ao nível ${event.level}`;
}

// Um aviso de cada vez, para dar tempo de ler
function announce(events: GameEvent[]) {
  events.forEach((event, index) => showToast(eventMessage(event), index * TOAST_STAGGER_MS));
}

export function recordAnalysis(tone: Tone, mode: InputMode) {
  const { state, events } = applyAnalysis(gameStore.get(), tone, mode);
  gameStore.set(state);
  announce(events);
}

export function recordRead(bookId: string) {
  const { state, events } = applyRead(gameStore.get(), bookId);
  if (state === gameStore.get()) return;
  gameStore.set(state);
  announce(events);
}

export function resetGame() {
  gameStore.set(INITIAL_GAME_STATE);
}

export function useGame(): GameState {
  return usePersistentStore(gameStore);
}
