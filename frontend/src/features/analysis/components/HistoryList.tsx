import { ChevronRight } from "lucide-react";
import { Link } from "react-router";
import { ROUTES } from "../../../config/routes";
import { buttonClass } from "../../../components/ui/button";
import { formatDateTime } from "../../../lib/format";
import { clearHistory, useHistory } from "../hooks/useHistory";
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
                className="group flex items-center gap-4 rounded-xl border border-line bg-card px-4 py-3 transition-colors duration-150 hover:border-line-strong hover:bg-raised"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm text-ink">{entry.excerpt}</span>
                  <span className="font-mono text-xs text-ink-3 tabular-nums">{formatDateTime(entry.analyzedAt)}</span>
                </span>
                <span className={`shrink-0 rounded-md px-2 py-0.5 text-xs font-medium ${TONE_PANEL[tone]} ${TONE_TEXT[tone]}`}>
                  {entry.label}
                </span>
                <ChevronRight size={16} strokeWidth={1.5} aria-hidden="true" className="shrink-0 text-ink-3 group-hover:text-ink" />
              </Link>
            </li>
          );
        })}
      </ul>
      <div className="mt-4 flex justify-center">
        <button type="button" onClick={clearHistory} className={buttonClass("secondary", "md")}>
          Apagar histórico
        </button>
      </div>
    </>
  );
}
