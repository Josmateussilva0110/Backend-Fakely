import { SectionHeading } from "../../../components/ui/SectionHeading";
import { plural } from "../../../lib/format";
import type { Tone } from "../lib/labels";
import type { Evidence, NewsAnalysis } from "../types";
import { EvidenceClipping } from "./EvidenceClipping";
import { TONE_FILL } from "./toneStyles";

type Group = { key: string; title: string; tone: Tone; items: Evidence[] };

export function EvidenceSection({ analysis }: { analysis: NewsAnalysis }) {
  const { evidences, result } = analysis;
  const groups: Group[] = [
    { key: "contradicting", title: "Contradizem a afirmação", tone: "bad", items: evidences.contradicting },
    { key: "supporting", title: "Sustentam a afirmação", tone: "ok", items: evidences.supporting },
  ];
  const visible = groups.filter((group) => group.items.length > 0);

  return (
    <section aria-labelledby="evidence-title" className="mt-12">
      <SectionHeading
        id="evidence-title"
        title="O que as fontes dizem"
        description={`${plural(result.supporting_sources, "fonte independente sustenta", "fontes independentes sustentam")} · ${plural(result.contradicting_sources, "contradiz", "contradizem")}`}
      />
      {visible.length === 0 ? (
        <p className="rounded-xl border border-dashed border-line-strong px-5 py-8 text-center text-ink-2">
          Nenhuma publicação encontrada confirma ou contradiz a afirmação.
        </p>
      ) : (
        <div className="flex flex-col gap-8">
          {visible.map((group) => (
            <div key={group.key}>
              <h3 className="mb-3 flex items-center justify-center gap-2 text-sm font-medium text-ink">
                <span aria-hidden="true" className={`size-2 rounded-full ${TONE_FILL[group.tone]}`} />
                {group.title}
                <span className="font-mono text-xs text-ink-3 tabular-nums">{group.items.length}</span>
              </h3>
              <div className="grid gap-3 md:grid-cols-2">
                {group.items.map((evidence) => (
                  <EvidenceClipping key={`${evidence.position}-${evidence.url}`} evidence={evidence} />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
