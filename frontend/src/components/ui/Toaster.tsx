import { useToasts } from "./toastStore";

export function Toaster() {
  const toasts = useToasts();
  return (
    <div
      role="status"
      aria-live="polite"
      className="toast-dock pointer-events-none fixed inset-x-0 z-20 flex flex-col items-center gap-2 px-4"
    >
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="animate-enter rounded-lg bg-ink px-4 py-2 text-sm font-medium text-page shadow-float"
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
}
