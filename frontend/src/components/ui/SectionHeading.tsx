import type { ReactNode } from "react";

type Props = { id?: string; title: string; description?: ReactNode; meta?: ReactNode };

export function SectionHeading({ id, title, description, meta }: Props) {
  return (
    <div className="mb-5">
      <h2 id={id} className="flex items-baseline gap-3 font-serif text-title font-medium text-ink">
        {title}
        {meta && <span className="font-sans text-sm font-normal text-ink-3 tabular-nums">{meta}</span>}
      </h2>
      {description && <p className="mt-1 max-w-2xl text-ink-2">{description}</p>}
    </div>
  );
}
