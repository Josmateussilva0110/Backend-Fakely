import type { GameState } from "../lib/progress";

export function StatsGrid({ state }: { state: GameState }) {
  const stats = [
    { label: "Análises", value: state.analyses },
    { label: "Possivelmente verdadeiras", value: state.ok },
    { label: "Inconclusivas", value: state.mid },
    { label: "Possivelmente falsas", value: state.bad },
    { label: "Links analisados", value: state.links },
    { label: "Dias seguidos", value: state.streak },
  ];
  return (
    // Celular: uma lista (nome à esquerda, número à direita), sem caixas de alturas diferentes quando o nome
    // quebra em duas linhas. A partir do tablet: grade de 3 colunas, 2 linhas completas
    <dl className="divide-y divide-line rounded-xl border border-line bg-card sm:grid sm:grid-cols-3 sm:gap-3 sm:divide-y-0 sm:rounded-none sm:border-0 sm:bg-transparent">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className="flex items-baseline justify-between gap-4 px-5 py-3 sm:flex-col sm:items-center sm:justify-start sm:gap-0 sm:rounded-xl sm:border sm:border-line sm:bg-card sm:p-5 sm:text-center"
        >
          <dt className="text-sm text-ink-2">{stat.label}</dt>
          <dd className="font-serif text-2xl leading-none text-ink tabular-nums sm:mt-1 sm:text-3xl">{stat.value}</dd>
        </div>
      ))}
    </dl>
  );
}
