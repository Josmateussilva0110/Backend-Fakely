import { RotateCcw } from "lucide-react";
import { Link, useParams } from "react-router";
import { buttonClass } from "../components/ui/button";
import { Spinner } from "../components/ui/Spinner";
import { StateMessage } from "../components/ui/StateMessage";
import { ClaimBlock } from "../features/analysis/components/ClaimBlock";
import { CopyResultButton } from "../features/analysis/components/CopyResultButton";
import { EvidenceSection } from "../features/analysis/components/EvidenceSection";
import { FactCheckerLinks } from "../features/analysis/components/FactCheckerLinks";
import { SignalsList } from "../features/analysis/components/SignalsList";
import { VerdictPanel } from "../features/analysis/components/VerdictPanel";
import { VerificationDetails } from "../features/analysis/components/VerificationDetails";
import { useAnalysis } from "../features/analysis/hooks/useAnalysis";
import { analysisErrorMessage, isNotFound } from "../features/analysis/lib/errors";
import { hostnameOf } from "../lib/url";
import { ROUTES } from "../config/routes";
import { PUBLIC_ID_PATTERN } from "../config/constants";
import { useDocumentTitle } from "../lib/useDocumentTitle";
import { ReadingSuggestions } from "../features/reading/components/ReadingSuggestions";

// Só identificadores no formato do back-end viram requisição
function parseId(value: string | undefined): string | null {
  return value && PUBLIC_ID_PATTERN.test(value) ? value : null;
}

const newAnalysisLink = (
  <Link to={ROUTES.home} className={buttonClass("primary", "lg")}>
    Nova análise
  </Link>
);

export function AnalysisPage() {
  const id = parseId(useParams().id);
  const { data: analysis, error, isPending, refetch, isFetching } = useAnalysis(id);
  useDocumentTitle(analysis ? analysis.result.label : "Resultado da análise");

  if (id === null || isNotFound(error)) {
    return (
      <div className="pt-16">
        <StateMessage headingLevel="h1" title="Análise não encontrada" description="O endereço pode estar incompleto ou a análise não existe mais." action={newAnalysisLink} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="pt-16">
        <StateMessage
          headingLevel="h1"
          tone="error"
          title="Não foi possível abrir a análise"
          description={analysisErrorMessage(error)}
          action={
            <button type="button" onClick={() => refetch()} disabled={isFetching} className={buttonClass("primary", "lg")}>
              <RotateCcw size={16} strokeWidth={1.5} aria-hidden="true" />
              Tentar de novo
            </button>
          }
        />
      </div>
    );
  }

  if (isPending) {
    return (
      <div role="status" className="flex flex-col items-center gap-4 py-24 text-ink-2">
        <Spinner label="Carregando" />
        Carregando a análise
      </div>
    );
  }

  const topic = analysis.claim || analysis.news.title || hostnameOf(analysis.news.url) || "";

  return (
    <div className="pt-10">
      <VerdictPanel analysis={analysis} />
      <ClaimBlock analysis={analysis} />
      <EvidenceSection analysis={analysis} />
      <SignalsList warnings={analysis.warnings} />
      <VerificationDetails verification={analysis.verification} />
      {topic && <FactCheckerLinks topic={topic} />}
      <ReadingSuggestions key={analysis.id} />

      <div className="mt-12 flex flex-wrap gap-3">
        {newAnalysisLink}
        <CopyResultButton analysis={analysis} />
      </div>
      <p className="mt-6 max-w-2xl text-meta text-ink-3">{analysis.disclaimer}</p>
    </div>
  );
}
