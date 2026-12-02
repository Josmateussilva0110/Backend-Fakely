import { useState } from "react";
import { SectionHeading } from "../components/ui/SectionHeading";
import { BookCard } from "../features/reading/components/BookCard";
import { WeeklyReading } from "../features/reading/components/WeeklyReading";
import { BOOK_CATEGORIES, BOOKS } from "../features/reading/data/books";
import { useSavedBooks } from "../features/reading/hooks/useSavedBooks";
import { useDocumentTitle } from "../lib/useDocumentTitle";

const ALL = "Todas";
const SAVED = "Salvas";
const FILTERS = [ALL, ...BOOK_CATEGORIES, SAVED];

export function ReadingsPage() {
  useDocumentTitle("Leituras");
  const [filter, setFilter] = useState(ALL);
  const saved = useSavedBooks();
  const books = BOOKS.filter((book) =>
    filter === ALL ? true : filter === SAVED ? saved.includes(book.id) : book.category === filter,
  );

  return (
    <>
      <WeeklyReading />
      <section aria-labelledby="library-title" className="mt-16">
        <SectionHeading
          id="library-title"
          title="Acervo de leituras"
          description="Obras literárias e filosóficas para treinar o pensamento crítico. Salve as que quiser ler e marque as concluídas para ganhar XP."
        />
        <div role="group" aria-label="Filtrar por tema" className="mb-5 flex flex-wrap justify-center gap-2">
          {FILTERS.map((item) => (
            <button
              key={item}
              type="button"
              aria-pressed={filter === item}
              onClick={() => setFilter(item)}
              className={`h-8 rounded-md border px-3 pointer-coarse:h-11 text-sm transition-colors duration-150 ${
                filter === item ? "border-ink bg-ink text-page" : "border-line-strong bg-card text-ink-2 hover:text-ink"
              }`}
            >
              {item === SAVED ? `${SAVED} · ${saved.length}` : item}
            </button>
          ))}
        </div>
        {books.length === 0 ? (
          <p className="text-center text-ink-2">Nenhuma obra salva ainda.</p>
        ) : (
          // A chave pelo filtro remonta a grade, e os cards entram de novo ao trocar de tema
          <div key={filter} className="grid gap-3 md:grid-cols-2">
            {books.map((book, index) => (
              <BookCard key={book.id} book={book} index={index} />
            ))}
          </div>
        )}
      </section>
    </>
  );
}
