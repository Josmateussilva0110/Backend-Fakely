import { Info, ShieldCheck, ShieldQuestion, TriangleAlert } from "lucide-react";
import { SectionHeading } from "../../../components/ui/SectionHeading";
import { categoryLabel } from "../lib/labels";
import type { Warnings } from "../types";

type Signal = { key: string; icon: typeof Info; text: string; tone: string };

function sourceSignal(assessment: Warnings["source_assessment"]): Signal | null {
  if (!assessment) return null;
  if (assessment.recognized && assessment.category) {
    const name = assessment.name ? `${assessment.name}, ` : "";
    return {
      key: "source",
      icon: ShieldCheck,
      tone: "text-ok",
      text: `O domínio ${assessment.domain} é reconhecido (${name}${categoryLabel(assessment.category).toLowerCase()}).`,
    };
  }
  return {
    key: "source",
    icon: ShieldQuestion,
    tone: "text-mid",
    text: `Não conhecemos o domínio ${assessment.domain}. Confirme quem publicou antes de confiar.`,
  };
}

export function SignalsList({ warnings }: { warnings: Warnings }) {
  const signals: Signal[] = [
    ...[sourceSignal(warnings.source_assessment)].filter((signal): signal is Signal => signal !== null),
    ...warnings.style_indicators.map((text, index) => ({ key: `style-${index}`, icon: TriangleAlert, tone: "text-mid", text })),
    ...warnings.limitations.map((text, index) => ({ key: `limit-${index}`, icon: Info, tone: "text-ink-3", text })),
  ];

  return (
    <section aria-labelledby="signals-title" className="mt-12">
      <SectionHeading
        id="signals-title"
        title="Sinais encontrados"
        description="Alertas sobre o estilo do texto e limites da análise. Eles não decidem o resultado."
      />
      {signals.length === 0 ? (
        <p className="text-ink-2">Nenhum sinal de alerta no texto.</p>
      ) : (
        <ul className="divide-y divide-line rounded-xl border border-line bg-card px-5">
          {signals.map(({ key, icon: Icon, text, tone }) => (
            <li key={key} className="flex gap-3 py-3 text-sm text-ink">
              <Icon size={18} strokeWidth={1.5} aria-hidden="true" className={`mt-0.5 shrink-0 ${tone}`} />
              {text}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
