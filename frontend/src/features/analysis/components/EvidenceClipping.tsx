import { ExternalLink } from "lucide-react";
import { formatDate } from "../../../lib/format";
import { safeExternalUrl } from "../../../lib/url";
import { categoryLabel } from "../lib/labels";
import type { Evidence } from "../types";

/** Uma publicação apresentada como recorte de jornal: fonte, data, manchete e trecho. */
export function EvidenceClipping({ evidence }: { evidence: Evidence }) {
  const url = safeExternalUrl(evidence.url);
  const meta = [evidence.source_name, categoryLabel(evidence.category), formatDate(evidence.published_at)].filter(Boolean);

  return (
    <article className="flex flex-col gap-2 rounded-xl border border-line bg-card p-5 shadow-soft">
      <p className="font-mono text-xs text-ink-3">{meta.join(" · ")}</p>
      <h4 className="font-serif text-lg leading-snug text-ink">
        {url ? (
          <a href={url} target="_blank" rel="noopener noreferrer" className="group hover:text-accent">
            {evidence.title}
            <ExternalLink size={14} strokeWidth={1.5} aria-hidden="true" className="ml-1 inline align-baseline text-ink-3 group-hover:text-accent" />
            <span className="sr-only"> (abre em nova aba)</span>
          </a>
        ) : (
          evidence.title
        )}
      </h4>
      {evidence.excerpt && <p className="text-sm text-ink-2">{evidence.excerpt}</p>}
      {(evidence.rating || !evidence.independent) && (
        <p className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-3">
          {evidence.rating && <span>Classificação da agência: “{evidence.rating}”</span>}
          {!evidence.independent && <span>Não conta como fonte independente</span>}
        </p>
      )}
    </article>
  );
}
