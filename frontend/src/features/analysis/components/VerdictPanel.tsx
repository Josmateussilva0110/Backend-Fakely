import { CircleAlert, CircleCheck, CircleHelp } from "lucide-react";
import { formatDateTime } from "../../../lib/format";
import { descriptionOf, toneOf, type Tone } from "../lib/labels";
import type { NewsAnalysis } from "../types";
import { ConfidenceMeter } from "./ConfidenceMeter";
import { TONE_PANEL, TONE_TEXT } from "./toneStyles";

const TONE_ICON: Record<Tone, typeof CircleCheck> = { ok: CircleCheck, mid: CircleHelp, bad: CircleAlert };

export function VerdictPanel({ analysis }: { analysis: NewsAnalysis }) {
  const { result } = analysis;
  const tone = toneOf(result.classification);
  const Icon = TONE_ICON[tone];

  return (
    <section aria-labelledby="verdict-title" className={`animate-enter rounded-2xl p-6 sm:p-8 ${TONE_PANEL[tone]}`}>
      <p className="flex items-center gap-2 font-mono text-xs text-ink-2 tabular-nums">
        Analisada em {formatDateTime(analysis.analyzed_at)}
      </p>
      <h1 id="verdict-title" className={`mt-3 flex items-center gap-3 font-serif text-hero-sm font-medium ${TONE_TEXT[tone]}`}>
        <Icon size={32} strokeWidth={1.5} aria-hidden="true" className="shrink-0" />
        {result.label}
      </h1>
      <div className="mt-3">
        <ConfidenceMeter confidence={result.confidence} label={result.confidence_label} tone={tone} />
      </div>
      <p className="mt-4 max-w-2xl text-ink">{descriptionOf(result.classification)}</p>
      <p className="mt-2 max-w-2xl text-ink-2">{result.justification}</p>
    </section>
  );
}
