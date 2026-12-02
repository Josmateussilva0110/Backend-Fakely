import { Moon, Sun } from "lucide-react";
import { toggleTheme, useTheme } from "../../features/theme/useTheme";

export function ThemeSwitch() {
  const theme = useTheme();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      role="switch"
      aria-checked={dark}
      aria-label="Tema escuro"
      title={dark ? "Usar tema claro" : "Usar tema escuro"}
      onClick={toggleTheme}
      className="touch-target relative flex h-8 w-15 shrink-0 items-center justify-between rounded-full border border-line-strong bg-raised px-2 text-ink-3 transition-colors duration-150 hover:border-ink-3"
    >
      <Sun size={14} strokeWidth={1.5} aria-hidden="true" />
      <Moon size={14} strokeWidth={1.5} aria-hidden="true" />
      <span
        aria-hidden="true"
        className={`absolute top-1 left-1 size-6 rounded-full bg-card shadow-soft ring-1 ring-line-strong transition-transform duration-200 ease-out ${dark ? "translate-x-7" : ""}`}
      />
    </button>
  );
}
