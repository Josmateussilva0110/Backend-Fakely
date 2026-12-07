import { ChevronRight } from "lucide-react";
import { Link } from "react-router";
import { HOME_SECTIONS, ROUTES } from "../../../config/routes";
import { buttonClass } from "../../../components/ui/button";
import { formatDateTime } from "../../../lib/format";
import { preloadAnalysisPage } from "../../../app/preload";
import { showUndoToast } from "../../../components/ui/toastStore";
import { clearHistory, restoreHistory, useHistory } from "../hooks/useHistory";
import { toneOf } from "../lib/labels";
import { TONE_PANEL, TONE_TEXT } from "./toneStyles";

export function HistoryList() {
  const history = useHistory();

  if (history.length === 0) {
    return <p className="text-center text-ink-2">Nenhuma análise ainda. As que você fizer aparecem aqui.</p>;
  }

  return (
    <>
      <ul className="flex flex-col gap-2">
        {history.map((entry) => {
          const tone = toneOf(entry.classification);
          return (
            <li key={entry.id}>
              <Link
                to={ROUTES.analysis(entry.id)}
                onPointerEnter={() => void preloadAnalysisPage()}
                onFocus={() => void preloadAnalysisPage()}
                className="group flex items-center gap-4 rounded-xl border border-line bg-card px-4 py-3 transition-colors duration-150 hover:border-line-strong hover:bg-raised"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm text-ink">{entry.excerpt}</span>
                  {/* Selo na linha da data: ao lado do texto, ele o espremia no celular */}
                  <span className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                    <span className="font-mono text-xs whitespace-nowrap text-ink-3 tabular-nums">{formatDateTime(entry.analyzedAt)}</span>
                    <span className={`rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap ${TONE_PANEL[tone]} ${TONE_TEXT[tone]}`}>
                      {entry.label}
                    </span>
                  </span>
                </span>
                <ChevronRight size={16} strokeWidth={1.5} aria-hidden="true" className="shrink-0 text-ink-3 group-hover:text-ink" />
              </Link>
            </li>
          );
        })}
      </ul>
      <div className="mt-4 flex justify-center">
        <button
          type="button"
          onClick={() => {
            const previous = clearHistory();
            showUndoToast("Histórico apagado", () => restoreHistory(previous));
            // O botão some junto com a lista: o foco vai para o título da seção, e não se perde no body
            const heading = document.getElementById(HOME_SECTIONS.history);
            heading?.setAttribute("tabindex", "-1");
            heading?.focus();
          }}
          className={buttonClass("danger", "md")}
        >
          Apagar histórico
        </button>
      </div>
    </>
  );
}
