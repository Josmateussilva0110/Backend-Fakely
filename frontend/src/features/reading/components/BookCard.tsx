import type { Book } from "../data/books";
import { BookActions } from "./BookActions";

type Props = { book: Book; index?: number };

export function BookCard({ book, index = 0 }: Props) {
  return (
    <article
      style={{ "--stagger": index }}
      className="animate-card-in stagger flex flex-col gap-2 rounded-xl border border-line bg-card p-5 transition-[transform,background-color,border-color,box-shadow] duration-350 ease-out hover:-translate-y-px hover:border-line-strong hover:bg-card-hover hover:shadow-soft"
    >
      <p className="text-xs text-ink-3">{book.category}</p>
      <h3 className="font-serif text-xl leading-snug text-ink">{book.title}</h3>
      <p className="text-sm text-ink-2">{book.author}</p>
      <p className="text-sm text-ink-2">{book.summary}</p>
      <p className="text-sm text-ink">
        <span className="font-medium">Para refletir:</span> {book.reflection}
      </p>
      <div className="mt-auto pt-2">
        <BookActions bookId={book.id} />
      </div>
    </article>
  );
}
