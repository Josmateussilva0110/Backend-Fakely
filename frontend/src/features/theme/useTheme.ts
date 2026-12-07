import { STORAGE_KEYS } from "../../config/constants";
import { createPersistentStore, usePersistentStore } from "../../lib/persistentStore";

export type Theme = "light" | "dark";

// O index.html já aplicou o tema antes da pintura; aqui só lemos o que ficou no <html>
const initialTheme: Theme = document.documentElement.dataset.theme === "dark" ? "dark" : "light";

const themeStore = createPersistentStore<Theme>(STORAGE_KEYS.theme, initialTheme, (raw) =>
  raw === "light" || raw === "dark" ? raw : null,
);

themeStore.subscribe(() => {
  const theme = themeStore.get();
  document.documentElement.dataset.theme = theme;
  // Barra de status do celular acompanha a troca (a mesma regra do public/theme.js)
  document.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]').forEach((meta) => {
    meta.media = meta.dataset.theme === theme ? "all" : "not all";
  });
});

export function toggleTheme() {
  themeStore.set((current) => (current === "dark" ? "light" : "dark"));
}

export function useTheme(): Theme {
  return usePersistentStore(themeStore);
}
