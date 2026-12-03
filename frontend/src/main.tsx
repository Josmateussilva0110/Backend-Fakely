import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app/App";
import { IS_DEMO } from "./config/env";
import "./styles/tailwind.css";

// Só o build de demonstração carrega este módulo; no site real ele nem entra no pacote
if (IS_DEMO) {
  const { installDemoApi } = await import("./demo/demoApi");
  installDemoApi();
}

const root = document.getElementById("root");
if (!root) throw new Error("Elemento #root não encontrado no index.html");

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
