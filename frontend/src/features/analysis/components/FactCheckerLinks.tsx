import { ArrowUpRight } from "lucide-react";
import { SectionHeading } from "../../../components/ui/SectionHeading";
import { FACT_CHECKERS, factCheckSearchUrl } from "../lib/factCheckers";

export function FactCheckerLinks({ topic }: { topic: string }) {
  return (
    <section aria-labelledby="checkers-title" className="mt-12">
      <SectionHeading
        id="checkers-title"
        title="Confira você também"
        description="Os mesmos sites que o Fakely consulta. Cada link abre uma busca sobre o tema no site."
      />
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {FACT_CHECKERS.map((checker) => (
          <li key={checker.domain}>
            <a
              href={factCheckSearchUrl(checker.domain, topic)}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex h-full flex-col gap-1 rounded-xl border border-line bg-card p-4 transition-colors duration-150 hover:border-line-strong hover:bg-raised"
            >
              <span className="flex items-center justify-between font-medium text-ink">
                {checker.name}
                <ArrowUpRight size={16} strokeWidth={1.5} aria-hidden="true" className="text-ink-3 group-hover:text-accent" />
              </span>
              <span className="text-sm text-ink-2">{checker.description}</span>
              <span className="font-mono text-xs text-ink-3">{checker.domain}</span>
              <span className="sr-only"> (abre em nova aba)</span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
