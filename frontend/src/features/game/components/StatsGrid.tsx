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
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      {stats.map((stat) => (
        <div key={stat.label} className="rounded-xl border border-line bg-card p-5 text-center">
          <dt className="text-sm text-ink-2">{stat.label}</dt>
          <dd className="mt-1 font-serif text-3xl leading-none text-ink tabular-nums">{stat.value}</dd>
        </div>
      ))}
    </dl>
  );
}
