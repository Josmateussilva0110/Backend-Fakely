import type { ReactNode } from "react";

type Props = { id?: string; title: string; description?: ReactNode; meta?: ReactNode };

/** Títulos de seção centralizados em todas as páginas. */
export function SectionHeading({ id, title, description, meta }: Props) {
  return (
    <div className="mb-5 text-center">
      <h2 id={id} className="flex flex-wrap items-baseline justify-center gap-x-3 font-serif text-title font-medium text-ink">
        {title}
        {meta && <span className="font-sans text-sm font-normal text-ink-3 tabular-nums">{meta}</span>}
      </h2>
      {description && <p className="mx-auto mt-1 max-w-2xl text-ink-2">{description}</p>}
    </div>
  );
}
