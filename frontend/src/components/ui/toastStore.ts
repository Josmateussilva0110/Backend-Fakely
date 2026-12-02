import { TOAST_DURATION_MS } from "../../config/constants";
import { useSyncExternalStore } from "react";

export type Toast = { id: number; message: string };

let toasts: Toast[] = [];
let nextId = 1;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((listener) => listener());
}

export function showToast(message: string, delayMs = 0) {
  window.setTimeout(() => {
    const toast = { id: nextId++, message };
    toasts = [...toasts, toast];
    emit();
    window.setTimeout(() => {
      toasts = toasts.filter((item) => item.id !== toast.id);
      emit();
    }, TOAST_DURATION_MS);
  }, delayMs);
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

const getSnapshot = () => toasts;

export function useToasts(): Toast[] {
  return useSyncExternalStore(subscribe, getSnapshot);
}
