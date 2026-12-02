import { STORAGE_KEYS } from "../../../config/constants";
import { createPersistentStore, usePersistentStore } from "../../../lib/persistentStore";
import { BOOKS } from "../data/books";

const knownIds = new Set(BOOKS.map((book) => book.id));

const savedStore = createPersistentStore<string[]>(STORAGE_KEYS.savedBooks, [], (raw) =>
  Array.isArray(raw) ? raw.filter((id): id is string => typeof id === "string" && knownIds.has(id)) : null,
);

export function toggleSavedBook(id: string) {
  savedStore.set((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
}

export function useSavedBooks(): string[] {
  return usePersistentStore(savedStore);
}
