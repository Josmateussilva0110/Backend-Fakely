import { useEffect } from "react";
import { useLocation, useNavigate } from "react-router";
import { SectionHeading } from "../components/ui/SectionHeading";
import { AnalysisForm } from "../features/analysis/components/AnalysisForm";
import { AnalysisProgress } from "../features/analysis/components/AnalysisProgress";
import { HistoryList } from "../features/analysis/components/HistoryList";
import { useCreateAnalysis } from "../features/analysis/hooks/useAnalysis";
import { addToHistory } from "../features/analysis/hooks/useHistory";
import { clearDraft } from "../features/analysis/lib/draft";
import { analysisErrorMessage } from "../features/analysis/lib/errors";
import { searchedSourcesText } from "../features/analysis/lib/factCheckers";
import { toneOf } from "../features/analysis/lib/labels";
import type { InputMode } from "../features/analysis/schemas/analysisForm";
import type { NewsAnalysisCreate } from "../features/analysis/types";
import { recordAnalysis } from "../features/game/hooks/useGame";
import { useDocumentTitle } from "../lib/useDocumentTitle";
import { preloadAnalysisPage } from "../app/preload";
import { HOME_SECTIONS, ROUTES } from "../config/routes";


const STEPS = [
  { title: "Envie o conteúdo", text: "Cole o texto da mensagem ou o link da notícia que você quer conferir." },
  { title: "Buscamos as fontes", text: "Extraímos a afirmação principal e procuramos o que sites de checagem e veículos jornalísticos publicaram sobre ela." },
  { title: "Veja o resultado", text: "Você recebe o veredito, o nível de confiança e as publicações que sustentam ou contradizem a afirmação." },
];

const FAQ = [
  { question: "O resultado é uma certeza?", answer: "Não. É uma indicação baseada nas publicações encontradas. Sempre confira as referências e as agências de checagem." },
  { question: "O que eu envio fica guardado?", answer: "O conteúdo enviado e o resultado ficam registrados no servidor para auditoria das análises. Cada resultado só abre por quem tem o link, que é aleatório. O histórico desta página fica só no seu navegador, e você pode apagá-lo quando quiser." },
  { question: "O que significa “inconclusiva”?", answer: "Que não encontramos publicações suficientes para sustentar ou contradizer a afirmação. Vale buscar fontes primárias." },
  {
    question: "Quais sites o Fakely consulta?",
    answer: `${searchedSourcesText}. No resultado, “Como esta verificação foi feita” mostra quais responderam naquela análise e quais estavam fora do ar.`,
  },
  { question: "Por que a análise demora alguns segundos?", answer: "Porque consultamos vários sites de checagem e de notícias e comparamos cada publicação com a afirmação antes de responder." },
];

export function HomePage() {
  useDocumentTitle(null);
  const navigate = useNavigate();
  const { hash } = useLocation();
  const createAnalysis = useCreateAnalysis();

  // Links do menu como /#perguntas rolam até a seção depois que a página monta
  useEffect(() => {
    if (!hash) return;
    document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
  }, [hash]);

  function handleSubmit(payload: NewsAnalysisCreate, mode: InputMode) {
    void preloadAnalysisPage();
    createAnalysis.mutate(payload, {
      onSuccess: (analysis) => {
        // Enviado com sucesso, o rascunho já cumpriu o papel: a próxima visita começa com o campo vazio
        clearDraft();
        addToHistory(analysis);
        recordAnalysis(toneOf(analysis.result.classification), mode);
        navigate(ROUTES.analysis(analysis.id));
      },
    });
  }

  // Depois do sucesso a tela de espera continua até a página de resultado abrir, sem a home piscar no meio
  const waiting = createAnalysis.isPending || createAnalysis.isSuccess;

  return (
    <>
      {waiting && <AnalysisProgress />}
      {/* O conteúdo fica montado (só escondido) durante a espera: se a API falhar, o texto colado continua no formulário */}
      <div hidden={waiting}>
      <section className="pt-12 pb-8 lg:pt-20">
        <div className="animate-enter mx-auto max-w-3xl text-center">
          <h1 className="font-serif text-hero-sm font-medium text-ink sm:text-hero">Será que isso é verdade?</h1>
          <p className="mx-auto mt-4 max-w-xl text-lg text-ink-2">
            Cole uma mensagem, manchete ou link e veja o que sites de checagem e jornais publicaram sobre ela
          </p>
          {/* O formulário fica centralizado, mas o conteúdo dele continua alinhado à esquerda */}
          <div className="mt-8 text-left">
            <AnalysisForm
              onSubmit={handleSubmit}
              submitting={createAnalysis.isPending}
              serverError={createAnalysis.isError ? analysisErrorMessage(createAnalysis.error) : null}
            />
          </div>
        </div>
      </section>

      <section aria-labelledby={HOME_SECTIONS.howItWorks} className="mt-16">
        <SectionHeading id={HOME_SECTIONS.howItWorks} title="Como funciona" />
        <ol className="grid gap-3 md:grid-cols-3">
          {STEPS.map((step, index) => (
            <li key={step.title} className="rounded-xl border border-line bg-card p-5">
              <span className="font-mono text-sm text-accent tabular-nums">{String(index + 1).padStart(2, "0")}</span>
              <h3 className="mt-2 font-medium text-ink">{step.title}</h3>
              <p className="mt-1 text-sm text-ink-2">{step.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby={HOME_SECTIONS.faq} className="mt-16">
        <SectionHeading id={HOME_SECTIONS.faq} title="Perguntas frequentes" />
        <div className="divide-y divide-line rounded-xl border border-line bg-card">
          {FAQ.map((item) => (
            <details key={item.question} className="group px-5 py-4">
              <summary className="cursor-pointer list-none font-medium text-ink marker:hidden">
                <span className="flex items-center justify-between gap-3">
                  {item.question}
                  <span aria-hidden="true" className="text-ink-3 transition-transform duration-200 group-open:rotate-45">
                    +
                  </span>
                </span>
              </summary>
              {/* Resposta a um clique: só um fade curto, que se repete a cada abertura (group-open) */}
              <p className="mt-2 text-ink-2 group-open:animate-fade-in">{item.answer}</p>
            </details>
          ))}
        </div>
      </section>

      <section aria-labelledby={HOME_SECTIONS.history} className="mt-16">
        <SectionHeading id={HOME_SECTIONS.history} title="Histórico" description="Suas últimas análises neste navegador." />
        <HistoryList />
      </section>
      </div>
    </>
  );
}
