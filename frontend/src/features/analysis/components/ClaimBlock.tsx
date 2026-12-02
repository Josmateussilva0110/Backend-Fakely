import { ExternalLink } from "lucide-react";
import { hostnameOf, safeExternalUrl } from "../../../lib/url";
import type { NewsAnalysis } from "../types";

/** A afirmação extraída, com o marca-texto que é a assinatura do Fakely. */
export function ClaimBlock({ analysis }: { analysis: NewsAnalysis }) {
  const claim = analysis.claim || analysis.news.title;
  const newsUrl = safeExternalUrl(analysis.news.url);

  return (
    <section aria-labelledby="claim-title" className="mt-6 rounded-2xl border border-line bg-card p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="claim-title" className="text-sm font-medium text-ink-2">
          Afirmação analisada
        </h2>
        {analysis.intent_label && <span className="text-meta text-ink-3">Tipo: {analysis.intent_label.toLowerCase()}</span>}
      </div>
      {claim ? (
        <blockquote className="mt-3 font-serif text-xl leading-relaxed text-ink">
          <span className="marker">{claim}</span>
        </blockquote>
      ) : (
        <p className="mt-3 text-ink-2">Não foi possível identificar uma afirmação verificável no conteúdo enviado.</p>
      )}
      {newsUrl && (
        <a
          href={newsUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-4 inline-flex items-center gap-2 text-sm text-accent hover:underline"
        >
          <ExternalLink size={16} strokeWidth={1.5} aria-hidden="true" />
          Link enviado: {hostnameOf(newsUrl)}
        </a>
      )}
    </section>
  );
}
