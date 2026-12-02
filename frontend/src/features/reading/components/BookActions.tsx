import { Bookmark, BookmarkCheck, Check } from "lucide-react";
import { XP_RULES } from "../../game/lib/progress";
import { recordRead, useGame } from "../../game/hooks/useGame";
import { toggleSavedBook, useSavedBooks } from "../hooks/useSavedBooks";

type Props = { bookId: string };

const actionClass =
  "inline-flex h-8 items-center gap-2 rounded-md border px-3 pointer-coarse:h-11 text-sm font-medium transition-[background-color,border-color,color,transform] duration-150 ease-out active:scale-98";

export function BookActions({ bookId }: Props) {
  const saved = useSavedBooks().includes(bookId);
  const read = useGame().readBooks.includes(bookId);
  const SaveIcon = saved ? BookmarkCheck : Bookmark;

  return (
    <div className="flex flex-wrap gap-2">
      <button
        type="button"
        aria-pressed={saved}
        onClick={() => toggleSavedBook(bookId)}
        className={`${actionClass} border-line-strong bg-transparent text-ink hover:bg-raised`}
      >
        <SaveIcon size={16} strokeWidth={1.5} aria-hidden="true" className={saved ? "text-accent" : "text-ink-3"} />
        {saved ? "Salva" : "Salvar"}
      </button>
      <button
        type="button"
        disabled={read}
        onClick={() => recordRead(bookId)}
        className={`${actionClass} ${read ? "border-transparent bg-ok-bg text-ok" : "border-line-strong bg-transparent text-ink hover:bg-raised"}`}
      >
        {read && <Check size={16} strokeWidth={1.5} aria-hidden="true" className="animate-fade-in" />}
        {read ? "Lida" : `Marcar como lida · +${XP_RULES.read} XP`}
      </button>
    </div>
  );
}
