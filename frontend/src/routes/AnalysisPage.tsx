import { ArrowLeft, RotateCcw } from "lucide-react";
import { Link, useParams } from "react-router";
import { buttonClass } from "../components/ui/button";
import { Spinner } from "../components/ui/Spinner";
import { StateMessage } from "../components/ui/StateMessage";
import { ClaimBlock } from "../features/analysis/components/ClaimBlock";
import { CopyResultButton } from "../features/analysis/components/CopyResultButton";
import { EvidenceSection } from "../features/analysis/components/EvidenceSection";
import { FactCheckerLinks } from "../features/analysis/components/FactCheckerLinks";
import { VerdictPanel } from "../features/analysis/components/VerdictPanel";
import { VerificationDetails } from "../features/analysis/components/VerificationDetails";
import { useAnalysis } from "../features/analysis/hooks/useAnalysis";
import { analysisErrorMessage, isNotFound } from "../features/analysis/lib/errors";
import { hostnameOf } from "../lib/url";
import { ROUTES } from "../config/routes";
import { PUBLIC_ID_PATTERN } from "../config/constants";
import { useDocumentTitle } from "../lib/useDocumentTitle";
import { ReadingSuggestions } from "../features/reading/components/ReadingSuggestions";
import { NextGoal } from "../features/game/components/NextGoal";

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
    <div className="pt-6">
      {/* Atalho para recomeçar logo no topo, sem rolar a página inteira (lei de Fitts, distância) */}
      <Link to={ROUTES.home} className={buttonClass("quiet", "md", "mb-4 -ml-2 px-2")}>
        <ArrowLeft size={16} strokeWidth={1.5} aria-hidden="true" />
        Nova análise
      </Link>
      <VerdictPanel analysis={analysis} />
      {/* Depois do veredito, os blocos entram na ordem de leitura, um passo de atraso cada */}
      <div style={{ "--stagger": 1 }} className="stagger animate-enter">
        <ClaimBlock analysis={analysis} />
      </div>
      {/* As evidências não ganham entrada própria: os recortes já entram um a um */}
      <EvidenceSection analysis={analysis} />
      {/* Depois dos recortes (que começam no passo 2): o último passo do stagger. Tudo daqui para baixo entra junto,
          senão o fim da página apareceria antes dos blocos de cima, que ainda estão invisíveis esperando a vez */}
      <div style={{ "--stagger": 6 }} className="stagger animate-enter">
        <VerificationDetails verification={analysis.verification} />
        {topic && <FactCheckerLinks topic={topic} />}
        <ReadingSuggestions key={analysis.id} />

        {/* Fechamento (regra do pico-fim): o que fazer agora e quanto falta para a próxima conquista, num só bloco */}
        <section aria-labelledby="next-step-title" className="mx-auto mt-12 max-w-xl rounded-2xl border border-line bg-card p-5 text-center shadow-soft sm:p-6">
          <h2 id="next-step-title" className="font-serif text-title text-ink">
            E agora?
          </h2>
          <p className="mt-1 text-sm text-ink-2">Compartilhe o resultado com quem enviou a mensagem ou confira outra</p>
          <div className="mt-4 flex flex-wrap justify-center gap-3">
            <CopyResultButton analysis={analysis} />
            {newAnalysisLink}
          </div>
          {/* Com todas as conquistas concluídas, o bloco (e o divisor) somem */}
          <NextGoal />
        </section>
        <p className="mx-auto mt-6 max-w-2xl text-meta text-ink-3">{analysis.disclaimer}</p>
      </div>
    </div>
  );
}
