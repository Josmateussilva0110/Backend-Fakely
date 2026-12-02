import { CalendarDays } from "lucide-react";
import { plural } from "../../../lib/format";
import { weeklyPick } from "../lib/weeklyPick";
import { BookActions } from "./BookActions";

const weekStart = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", timeZone: "UTC" });

export function WeeklyReading() {
  const { book, startedAt, daysLeft, upcoming } = weeklyPick();

  return (
    <section aria-labelledby="weekly-title" className="animate-enter mt-10 rounded-2xl border border-line bg-card p-5 text-center shadow-soft sm:p-8">
      <p className="flex items-center justify-center gap-2 text-sm text-ink-2">
        <CalendarDays size={16} strokeWidth={1.5} aria-hidden="true" className="text-ink-3" />
        Leitura da semana, desde {weekStart.format(startedAt)}
      </p>
      <h1 id="weekly-title" className="mt-3 font-serif text-display font-medium text-ink sm:text-hero-sm">
        {book.title}
      </h1>
      <p className="mt-1 text-ink-2">
        {book.author} · {book.category}
      </p>
      <p className="mx-auto mt-4 max-w-2xl text-left text-ink">{book.summary}</p>
      <p className="mx-auto mt-3 max-w-2xl text-left text-ink">
        <span className="font-medium">Para refletir:</span> {book.reflection}
      </p>
      <div className="mt-5 flex justify-center">
        <BookActions bookId={book.id} />
      </div>
      <div className="mt-6 border-t border-line pt-4 text-sm text-ink-2">
        <p>
          Próximas semanas: {upcoming.map((item) => item.title).join(" · ")}
        </p>
        <p className="mt-1 text-ink-3">Nova recomendação em {plural(daysLeft, "dia", "dias")}</p>
      </div>
    </section>
  );
}
