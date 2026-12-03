import { Outlet, ScrollRestoration, useNavigation } from "react-router";
import type { MouseEvent } from "react";
import { Toaster } from "../ui/Toaster";
import { AppHeader } from "./AppHeader";

// Move o foco sem mexer no endereço: com rotas depois do # (demonstração), "#conteudo" viraria uma rota
function skipToContent(event: MouseEvent<HTMLAnchorElement>) {
  event.preventDefault();
  const main = document.getElementById("conteudo");
  main?.focus();
  main?.scrollIntoView();
}

export function AppLayout() {
  // Páginas carregadas sob demanda: uma barra fina mostra que o clique foi recebido
  const navigating = useNavigation().state === "loading";
  return (
    <div className="flex min-h-dvh flex-col">
      {navigating && (
        <div role="status" aria-label="Carregando página" className="fixed inset-x-0 top-0 z-30 h-0.5 animate-pulse bg-accent" />
      )}
      <a
        href="#conteudo"
        onClick={skipToContent}
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-30 focus:rounded-lg focus:bg-card focus:px-4 focus:py-2"
      >
        Pular para o conteúdo
      </a>
      <AppHeader />
      <main id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-5xl flex-1 px-5 pb-16">
        <Outlet />
      </main>
      <footer className="safe-bottom border-t border-line pt-6 text-center text-meta text-ink-3">
        Fakely · pense antes de compartilhar
      </footer>
      <Toaster />
      {/* Chave pelo caminho: sem isso, toda primeira carga usa a chave "default" e herda a rolagem de outra página */}
      <ScrollRestoration getKey={(location) => location.pathname} />
    </div>
  );
}
