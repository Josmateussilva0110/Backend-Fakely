import { CircleAlert } from "lucide-react";
import { ConfidenceMeter } from "./ConfidenceMeter";

// Exemplo fixo do formato do resultado, ao lado do formulário; não é uma análise real
const SAMPLE = {
  claim: "Ivermectina tem 70% de eficácia contra a Covid",
  clippings: [
    { meta: "Agência de checagem · 2021", title: "É falso que estudo comprove eficácia da ivermectina contra a Covid" },
    { meta: "Fonte oficial · 2021", title: "Não há evidência de benefício do medicamento no tratamento da doença" },
  ],
};

export function ResultPreview() {
  return (
    <figure aria-label="Exemplo de resultado" className="relative">
      <div className="rounded-2xl border border-line bg-card p-5 shadow-float">
        <div className="rounded-xl bg-bad-bg p-4">
          <p className="font-mono text-xs text-ink-2">Exemplo de resultado</p>
          <p className="mt-2 flex items-center gap-2 font-serif text-2xl font-medium text-bad">
            <CircleAlert size={22} strokeWidth={1.5} aria-hidden="true" />
            Possivelmente falsa
          </p>
          <div className="mt-2">
            <ConfidenceMeter confidence="high" label="Alta" tone="bad" />
          </div>
        </div>

        <p className="mt-4 text-xs text-ink-3">Afirmação analisada</p>
        <p className="mt-1 font-serif text-lg leading-relaxed text-ink">
          <span className="marker">{SAMPLE.claim}</span>
        </p>

        <p className="mt-4 flex items-center gap-2 text-xs text-ink-2">
          <span aria-hidden="true" className="size-2 rounded-full bg-bad" />
          Contradizem a afirmação
        </p>
        <div className="mt-2 flex flex-col gap-2">
          {SAMPLE.clippings.map((clipping) => (
            <div key={clipping.title} className="rounded-lg border border-line bg-page px-3 py-2">
              <p className="font-mono text-xs text-ink-3">{clipping.meta}</p>
              <p className="font-serif text-body leading-snug text-ink">{clipping.title}</p>
            </div>
          ))}
        </div>
      </div>
      <figcaption className="sr-only">
        Exemplo: a afirmação sobre a ivermectina aparece como possivelmente falsa, com publicações que a contradizem
      </figcaption>
    </figure>
  );
}
