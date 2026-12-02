import { confidenceLevel, type Tone } from "../lib/labels";
import type { Confidence } from "../types";
import { TONE_FILL } from "./toneStyles";

type Props = { confidence: Confidence | null; label: string | null; tone: Tone };

const SEGMENTS = [1, 2, 3];

export function ConfidenceMeter({ confidence, label, tone }: Props) {
  if (!confidence) return null;
  const level = confidenceLevel(confidence);
  return (
    <div className="flex items-center gap-3">
      <div className="flex gap-1" aria-hidden="true">
        {SEGMENTS.map((segment) => (
          <span key={segment} className={`h-1.5 w-6 rounded-full ${segment <= level ? TONE_FILL[tone] : "bg-line-strong"}`} />
        ))}
      </div>
      <span className="text-sm text-ink-2">Confiança {label?.toLowerCase()}</span>
    </div>
  );
}
