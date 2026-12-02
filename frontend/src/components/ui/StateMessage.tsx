import type { ReactNode } from "react";

type Props = {
  title: string;
  description?: string;
  action?: ReactNode;
  tone?: "neutral" | "error";
  // h1 quando a mensagem é o título da página (erro, 404)
  headingLevel?: "h1" | "h2";
};

/** Mensagem de estado vazio ou de erro, com uma ação opcional. */
export function StateMessage({ title, description, action, tone = "neutral", headingLevel = "h2" }: Props) {
  const Heading = headingLevel;
  return (
    <div
      role={tone === "error" ? "alert" : undefined}
      className="rounded-2xl border border-line bg-card px-6 py-12 text-center"
    >
      <Heading className={`font-serif text-2xl ${tone === "error" ? "text-bad" : "text-ink"}`}>{title}</Heading>
      {description && <p className="mx-auto mt-2 max-w-md text-ink-2">{description}</p>}
      {action && <div className="mt-6 flex justify-center gap-3">{action}</div>}
    </div>
  );
}
