import { Check } from "lucide-react";
import { useEffect, useState } from "react";
import { ANALYSIS_PROGRESS_TAU_MS, ANALYSIS_STEP_DURATIONS_MS, ANALYSIS_TICK_MS } from "../../../config/constants";
import { ProgressBar } from "../../../components/ui/ProgressBar";
import { Spinner } from "../../../components/ui/Spinner";

const STEPS = [
  "Lendo o conteúdo",
  "Identificando a afirmação principal",
  "Buscando publicações em fontes confiáveis",
  "Comparando o que cada fonte diz",
  "Montando o resultado",
];

// Sem resposta ainda, a barra nunca chega ao fim para não prometer o que não aconteceu
const MAX_PROGRESS_WHILE_WAITING = 0.95;

// Momento em que cada etapa começa, somando as durações das anteriores
const STEP_STARTS = ANALYSIS_STEP_DURATIONS_MS.reduce<number[]>((starts, duration) => [...starts, (starts.at(-1) ?? 0) + duration], [0]);
const LAST_STEP_START = STEP_STARTS[STEPS.length - 1];

function stepAt(elapsed: number): number {
  return STEP_STARTS.findLastIndex((start) => elapsed >= start);
}

/** As etapas avançam por tempo enquanto a API trabalha; a barra anda cada vez mais devagar até a resposta chegar. */
export function AnalysisProgress() {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const startedAt = performance.now();
    const timer = window.setInterval(() => setElapsed(performance.now() - startedAt), ANALYSIS_TICK_MS);
    return () => window.clearInterval(timer);
  }, []);

  const step = Math.min(stepAt(elapsed), STEPS.length - 1);
  const progress = MAX_PROGRESS_WHILE_WAITING * (1 - Math.exp(-elapsed / ANALYSIS_PROGRESS_TAU_MS));

  return (
    <section aria-labelledby="progress-title" className="animate-enter mx-auto max-w-md py-12 text-center sm:py-24">
      <Spinner label="Analisando" />
      <h1 id="progress-title" className="mt-6 font-serif text-title text-ink">
        Analisando a informação
      </h1>
      <p className="mt-1 text-ink-2">
        {/* Prazo concreto em vez de "alguns segundos": a espera pesa menos quando se sabe quanto falta */}
        {elapsed >= LAST_STEP_START ? "Quase lá, falta pouco" : "Costuma levar de 10 a 20 segundos"}
      </p>
      <div className="mt-6">
        <ProgressBar value={progress} label="Progresso da análise" />
      </div>
      <ol aria-live="polite" className="mx-auto mt-6 flex max-w-xs flex-col gap-2 text-left text-sm">
        {STEPS.map((label, index) => {
          const done = index < step;
          const current = index === step;
          return (
            <li
              key={label}
              aria-current={current ? "step" : undefined}
              className={`flex items-center gap-2 transition-colors duration-150 ${done ? "text-ok" : current ? "font-medium text-ink" : "text-ink-3"}`}
            >
              <span className="flex size-4 items-center justify-center" aria-hidden="true">
                {done ? (
                  <Check size={16} strokeWidth={1.5} className="animate-check-in" />
                ) : (
                  <span className={`size-1.5 rounded-full transition-colors duration-150 ${current ? "bg-accent" : "bg-line-strong"}`} />
                )}
              </span>
              {label}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
