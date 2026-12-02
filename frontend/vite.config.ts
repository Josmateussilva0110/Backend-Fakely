import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, strictPort: true },
  // Sem source maps em produção: o código-fonte não vai para o servidor público
  build: { sourcemap: false },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
