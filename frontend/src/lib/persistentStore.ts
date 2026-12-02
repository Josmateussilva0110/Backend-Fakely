import { useSyncExternalStore } from "react";

export type PersistentStore<T> = {
  get: () => T;
  set: (next: T | ((current: T) => T)) => void;
  subscribe: (listener: () => void) => () => void;
};

/**
 * Estado guardado no localStorage e compartilhado entre componentes.
 * `parse` valida o que foi lido: dado corrompido ou adulterado vira o valor inicial.
 */
export function createPersistentStore<T>(key: string, initial: T, parse: (raw: unknown) => T | null): PersistentStore<T> {
  const listeners = new Set<() => void>();
  let value = read();

  function read(): T {
    try {
      const raw = localStorage.getItem(key);
      if (raw === null) return initial;
      return parse(JSON.parse(raw)) ?? initial;
    } catch {
      // Armazenamento indisponível (modo privado) ou JSON inválido
      return initial;
    }
  }

  function write(next: T) {
    try {
      localStorage.setItem(key, JSON.stringify(next));
    } catch {
      // Sem armazenamento, o estado vale só para esta visita
    }
  }

  // Mantém abas abertas em sincronia
  if (typeof window !== "undefined") {
    window.addEventListener("storage", (event) => {
      if (event.key !== key) return;
      value = read();
      listeners.forEach((listener) => listener());
    });
  }

  return {
    get: () => value,
    set(next) {
      value = typeof next === "function" ? (next as (current: T) => T)(value) : next;
      write(value);
      listeners.forEach((listener) => listener());
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

export function usePersistentStore<T>(store: PersistentStore<T>): T {
  return useSyncExternalStore(store.subscribe, store.get, store.get);
}
