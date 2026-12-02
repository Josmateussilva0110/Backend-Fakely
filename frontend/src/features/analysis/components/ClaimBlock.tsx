import { ExternalLink } from "lucide-react";
import { hostnameOf, safeExternalUrl } from "../../../lib/url";
import type { NewsAnalysis } from "../types";

/** A afirmação extraída, apresentada como citação de jornal. */
export function ClaimBlock({ analysis }: { analysis: NewsAnalysis }) {
  const claim = analysis.claim || analysis.news.title;
  const newsUrl = safeExternalUrl(analysis.news.url);
  const intent = analysis.intent_label ? `Tipo: ${analysis.intent_label.toLowerCase()}` : null;

  return (
    <section aria-labelledby="claim-title" className="mt-10 border-y border-line py-10 text-center">
      <h2 id="claim-title" className="text-sm text-ink-3">
        Afirmação analisada
      </h2>
      {claim ? (
        <blockquote className="mx-auto mt-4 max-w-3xl font-serif text-2xl leading-snug text-balance text-ink sm:text-3xl">
          <span aria-hidden="true" className="text-accent">
            “
          </span>
          <span>{claim}</span>
          <span aria-hidden="true" className="text-accent">
            ”
          </span>
        </blockquote>
      ) : (
        <p className="mt-4 text-ink-2">Não foi possível identificar uma afirmação verificável no conteúdo enviado.</p>
      )}
      {(intent || newsUrl) && (
        <p className="mt-5 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-meta text-ink-3">
          {intent && <span>{intent}</span>}
          {intent && newsUrl && <span aria-hidden="true">·</span>}
          {newsUrl && (
            <a
              href={newsUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-accent hover:underline"
            >
              <ExternalLink size={14} strokeWidth={1.5} aria-hidden="true" />
              Link enviado: {hostnameOf(newsUrl)}
              <span className="sr-only"> (abre em nova aba)</span>
            </a>
          )}
        </p>
      )}
    </section>
  );
}
