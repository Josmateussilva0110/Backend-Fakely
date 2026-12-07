import { TOAST_DURATION_MS, TOAST_EXIT_MS, UNDO_TOAST_DURATION_MS } from "../../config/constants";
import { useSyncExternalStore } from "react";

export type ToastAction = { label: string; onClick: () => void };
// leaving: já saiu da fila e está tocando a animação de saída antes de deixar o DOM
export type Toast = { id: number; message: string; action?: ToastAction; leaving?: boolean };

let toasts: Toast[] = [];
let nextId = 1;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((listener) => listener());
}

// Tempo que falta para cada aviso sumir; pausado enquanto a pessoa está com o mouse ou o foco nele (WCAG 2.2.1)
type Timer = { remaining: number; startedAt: number; handle: number | null };
const timers = new Map<number, Timer>();

export function dismissToast(id: number) {
  const timer = timers.get(id);
  if (timer?.handle) window.clearTimeout(timer.handle);
  timers.delete(id);
  if (!toasts.some((item) => item.id === id && !item.leaving)) return;
  // Marca a saída e só tira do DOM quando a transição termina; sem isso o aviso sumiria de uma vez
  toasts = toasts.map((item) => (item.id === id ? { ...item, leaving: true } : item));
  emit();
  window.setTimeout(() => {
    toasts = toasts.filter((item) => item.id !== id);
    emit();
  }, TOAST_EXIT_MS);
}

function startTimer(id: number, remaining: number) {
  timers.set(id, { remaining, startedAt: Date.now(), handle: window.setTimeout(() => dismissToast(id), remaining) });
}

export function pauseToast(id: number) {
  const timer = timers.get(id);
  if (!timer?.handle) return;
  window.clearTimeout(timer.handle);
  timers.set(id, { ...timer, remaining: timer.remaining - (Date.now() - timer.startedAt), handle: null });
}

export function resumeToast(id: number) {
  const timer = timers.get(id);
  if (!timer || timer.handle) return;
  startTimer(id, Math.max(timer.remaining, 0));
}

export function showToast(message: string, delayMs = 0, action?: ToastAction) {
  window.setTimeout(() => {
    const toast = { id: nextId++, message, action };
    toasts = [...toasts, toast];
    emit();
    // Com ação (Desfazer), o aviso fica mais tempo: dá tempo de ler e alcançar o botão
    startTimer(toast.id, action ? UNDO_TOAST_DURATION_MS : TOAST_DURATION_MS);
  }, delayMs);
}

/** Lei de Murphy: apaga na hora, mas oferece "Desfazer" por alguns segundos em vez de perguntar antes. */
export function showUndoToast(message: string, undo: () => void) {
  showToast(message, 0, { label: "Desfazer", onClick: undo });
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

const getSnapshot = () => toasts;

export function useToasts(): Toast[] {
  return useSyncExternalStore(subscribe, getSnapshot);
}
