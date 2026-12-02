import { StateMessage } from "../components/ui/StateMessage";
import { buttonClass } from "../components/ui/button";

/** Tela de erro do router: a página nunca fica em branco quando um componente falha. */
export function RouteError() {
  return (
    <main className="mx-auto max-w-5xl px-5 pt-16">
      <StateMessage
        headingLevel="h1"
        tone="error"
        title="Algo deu errado"
        description="Um erro inesperado impediu esta página de abrir. Recarregue para tentar de novo."
        action={
          <button type="button" onClick={() => window.location.reload()} className={buttonClass("primary", "lg")}>
            Recarregar
          </button>
        }
      />
    </main>
  );
}
