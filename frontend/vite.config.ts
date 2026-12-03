import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, strictPort: true },
  // Demonstração: caminhos relativos, para a página abrir de qualquer endereço (ex.: um artefato)
  base: mode === "demo" ? "./" : "/",
  // Sem source maps em produção: o código-fonte não vai para o servidor público
  build: { sourcemap: false, outDir: mode === "demo" ? "dist-demo" : "dist" },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
}));
