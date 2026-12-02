import { ChevronDown } from "lucide-react";
import { statusLabel } from "../lib/labels";
import type { Verification } from "../types";

export function VerificationDetails({ verification }: { verification: Verification }) {
  const rows = [
    { label: "Situação", value: statusLabel(verification.status) },
    { label: "Fontes consultadas", value: verification.sources_checked.join(", ") || "Nenhuma" },
    ...(verification.sources_failed.length ? [{ label: "Fora do ar", value: verification.sources_failed.join(", ") }] : []),
    { label: "Método", value: `${verification.method} · ${verification.model_version}` },
  ];

  return (
    <details className="group mt-12 rounded-xl border border-line bg-card">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 text-sm font-medium text-ink">
        Como esta verificação foi feita
        <ChevronDown size={16} strokeWidth={1.5} aria-hidden="true" className="text-ink-3 transition-transform duration-200 group-open:rotate-180" />
      </summary>
      <div className="border-t border-line px-5 py-4">
        <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-4">
          {rows.map((row) => (
            <div key={row.label} className="contents">
              <dt className="text-ink-3 sm:col-span-1">{row.label}</dt>
              <dd className="text-ink sm:col-span-3">{row.value}</dd>
            </div>
          ))}
          {verification.keywords.length > 0 && (
            <div className="contents">
              <dt className="text-ink-3 sm:col-span-1">Palavras buscadas</dt>
              <dd className="flex flex-wrap gap-1 sm:col-span-3">
                {verification.keywords.map((keyword) => (
                  <span key={keyword} className="rounded-sm bg-raised px-2 py-0.5 font-mono text-xs text-ink-2">
                    {keyword}
                  </span>
                ))}
              </dd>
            </div>
          )}
        </dl>
      </div>
    </details>
  );
}
