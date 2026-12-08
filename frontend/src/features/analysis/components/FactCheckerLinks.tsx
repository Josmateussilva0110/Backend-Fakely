import { ArrowUpRight } from "lucide-react";
import { SectionHeading } from "../../../components/ui/SectionHeading";
import { FACT_CHECKER_GROUPS, factCheckSearchUrl } from "../lib/factCheckers";

export function FactCheckerLinks({ topic }: { topic: string }) {
  return (
    <section aria-labelledby="checkers-title" className="mt-12">
      <SectionHeading
        id="checkers-title"
        title="Confira você também"
        description="Os mesmos sites que o Fakely consulta. Cada link abre uma busca sobre o tema no site."
      />
      <div className="flex flex-col gap-8">
        {FACT_CHECKER_GROUPS.map(({ key, title, checkers }) => {
          return (
            <div key={key}>
              <h3 className="mb-3 flex items-center justify-center gap-2 text-sm font-medium text-ink">
                {title}
                <span className="font-mono text-xs text-ink-3 tabular-nums">{checkers.length}</span>
              </h3>
              {/* Mesmas 3 colunas nos dois grupos, para os cartões alinharem. Com 2 colunas (tablet), o último
                  cartão de um grupo ímpar ocupa a linha toda, em vez de ficar sozinho com um vão ao lado */}
              <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {checkers.map((checker) => (
                  <li key={checker.domain} className="sm:max-lg:odd:last:col-span-2">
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
            </div>
          );
        })}
      </div>
    </section>
  );
}
