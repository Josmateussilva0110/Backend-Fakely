import { Link } from "react-router";
import { ROUTES } from "../config/routes";
import { buttonClass } from "../components/ui/button";
import { StateMessage } from "../components/ui/StateMessage";
import { useDocumentTitle } from "../lib/useDocumentTitle";

export function NotFoundPage() {
  useDocumentTitle("Página não encontrada");
  return (
    <div className="pt-16">
      <StateMessage
        headingLevel="h1"
        title="Página não encontrada"
        description="O endereço pode estar errado ou a página mudou de lugar."
        action={
          <Link to={ROUTES.home} className={buttonClass("primary", "lg")}>
            Ir para o início
          </Link>
        }
      />
    </div>
  );
}
