import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ mode }) => {
  // Modo túnel (npm run tunnel): o build é servido pelo `vite preview`, exposto pelo Cloudflare Tunnel
  const env = loadEnv(mode, process.cwd(), "");
  const tunnelApiTarget = env.TUNNEL_API_TARGET || "http://localhost:8000";

  return {
    plugins: [react(), tailwindcss()],
    server: { port: 5173, strictPort: true },
    preview: {
      // Só loopback: com FORWARDED_IP_HOPS=2, um acesso direto pela rede local poderia forjar o IP do limite
      host: "127.0.0.1",
      port: 4173,
      strictPort: true,
      // Página exposta na internet: os cabeçalhos do back-end só saem nas respostas de /api
      headers: {
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
      },
      // Só o endereço do túnel; outros nomes de host continuam bloqueados (proteção contra DNS rebinding)
      allowedHosts: [".trycloudflare.com"],
      // Só /api vai para a API (mesma origem, sem CORS); /docs e /health continuam fechados para fora.
      // xfwd acrescenta o IP de quem chamou no X-Forwarded-For, para o limite por IP (FORWARDED_IP_HOPS=2)
      proxy: { "/api": { target: tunnelApiTarget, xfwd: true } },
    },
    // Sem source maps em produção: o código-fonte não vai para o servidor público
    build: { sourcemap: false },
    test: { environment: "node", include: ["src/**/*.test.ts"] },
  };
});
