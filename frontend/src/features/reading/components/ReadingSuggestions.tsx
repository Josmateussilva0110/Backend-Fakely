import { Lightbulb } from "lucide-react";
import { useState } from "react";
import { READING_SUGGESTIONS } from "../../../config/constants";
import { SectionHeading } from "../../../components/ui/SectionHeading";
import { pickRandomBooks } from "../lib/weeklyPick";

/** Três leituras sorteadas uma vez por resultado. */
export function ReadingSuggestions() {
  const [books] = useState(() => pickRandomBooks(READING_SUGGESTIONS));
  const [revealed, setRevealed] = useState<string[]>([]);

  return (
    <section aria-labelledby="suggestions-title" className="mt-12">
      <SectionHeading
        id="suggestions-title"
        title="Para pensar com mais calma"
        description="Leituras que ajudam a duvidar com método e a separar fato de opinião."
      />
      <div className="grid gap-3 md:grid-cols-3">
        {books.map((book) => {
          const open = revealed.includes(book.id);
          return (
            <article key={book.id} className="flex flex-col gap-2 rounded-xl border border-line bg-card p-5">
              <h3 className="font-serif text-lg leading-snug text-ink">{book.title}</h3>
              <p className="text-sm text-ink-3">{book.author}</p>
              <p className="text-sm text-ink-2">{book.summary}</p>
              <div className="mt-auto pt-2" aria-live="polite">
                {open ? (
                  <p className="flex gap-2 text-sm text-ink">
                    <Lightbulb size={16} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0 text-mid" />
                    {book.reflection}
                  </p>
                ) : (
                  <button
                    type="button"
                    onClick={() => setRevealed((current) => [...current, book.id])}
                    className="text-sm font-medium text-accent hover:underline pointer-coarse:py-3"
                  >
                    Ver pergunta para refletir
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
