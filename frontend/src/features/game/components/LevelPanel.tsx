import { ProgressBar } from "../../../components/ui/ProgressBar";
import { levelFor } from "../lib/progress";

export function LevelPanel({ xp }: { xp: number }) {
  const { level, title, xpInLevel, xpForNext } = levelFor(xp);
  return (
    <section aria-labelledby="level-title" className="animate-enter mt-10 flex flex-col items-center gap-5 rounded-2xl text-center border border-line bg-card p-5 shadow-soft sm:p-8">
      <div className="flex size-20 shrink-0 flex-col items-center justify-center rounded-xl bg-raised">
        <span className="text-xs text-ink-3">Nível</span>
        <span className="font-serif text-4xl leading-none text-ink tabular-nums">{level}</span>
      </div>
      <div className="w-full max-w-md">
        <h1 id="level-title" className="font-serif text-title text-ink">
          {title}
        </h1>
        <p className="mt-1 text-sm text-ink-2 tabular-nums">
          {xp} XP no total · faltam {xpForNext - xpInLevel} XP para o nível {level + 1}
        </p>
        <div className="mt-3">
          <ProgressBar value={xpInLevel / xpForNext} label={`Progresso até o nível ${level + 1}`} />
        </div>
      </div>
    </section>
  );
}
