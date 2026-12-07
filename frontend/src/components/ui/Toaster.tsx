import { TOAST_EXIT_MS } from "../../config/constants";
import { dismissToast, pauseToast, resumeToast, useToasts } from "./toastStore";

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
          data-leaving={toast.leaving || undefined}
          style={{ "--toast-exit": `${TOAST_EXIT_MS}ms` }}
          onPointerEnter={() => pauseToast(toast.id)}
          onPointerLeave={() => resumeToast(toast.id)}
          onFocus={() => pauseToast(toast.id)}
          onBlur={() => resumeToast(toast.id)}
          className={`toast flex items-center gap-3 rounded-lg bg-ink py-2 pl-4 text-sm font-medium text-page shadow-float ${toast.action ? "pr-2" : "pr-4"}`}
        >
          {toast.message}
          {toast.action && (
            // O aviso inteiro ignora cliques (não cobre a página); só o botão de ação recebe
            <button
              type="button"
              onClick={() => {
                toast.action?.onClick();
                dismissToast(toast.id);
              }}
              className="pointer-events-auto h-8 rounded-md px-3 text-page underline-offset-4 transition-colors duration-150 hover:bg-page/15 hover:underline focus-visible:outline-page pointer-coarse:h-11"
            >
              {toast.action.label}
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
