import {
  BookOpen, ChartColumn, Check, Compass, Crown, Fingerprint, Flag, Flame, Link2, Search, Sprout, Type,
} from "lucide-react";
import { ProgressBar } from "../../../components/ui/ProgressBar";
import type { Achievement, AchievementIcon } from "../lib/achievements";
import type { GameState } from "../lib/progress";

const ICONS: Record<AchievementIcon, typeof Sprout> = {
  sprout: Sprout, search: Search, fingerprint: Fingerprint, compass: Compass, chart: ChartColumn, crown: Crown,
  link: Link2, text: Type, flag: Flag, check: Check, flame: Flame, book: BookOpen,
};

type Props = { achievement: Achievement; state: GameState; next?: boolean };

export function AchievementCard({ achievement, state, next = false }: Props) {
  const Icon = ICONS[achievement.icon];
  const unlocked = state.achievements.includes(achievement.id);
  const progress = Math.min(achievement.progress(state), achievement.goal);

  return (
    // A próxima conquista se destaca das outras (efeito von Restorff): borda e etiqueta de destaque
    <li className={`flex gap-4 rounded-xl border bg-card p-4 ${unlocked ? "border-ok" : next ? "border-accent" : "border-line"}`}>
      <span
        aria-hidden="true"
        className={`flex size-11 shrink-0 items-center justify-center rounded-lg ${unlocked ? "bg-ok-bg text-ok" : "bg-raised text-ink-3"}`}
      >
        <Icon size={18} strokeWidth={1.5} />
      </span>
      <div className="min-w-0 flex-1">
        <h4 className="flex flex-wrap items-center gap-x-2 font-medium text-ink">
          {achievement.title}
          {next && <span className="text-xs font-normal text-accent">Mais perto de concluir</span>}
        </h4>
        <p className="text-sm text-ink-2">{achievement.description}</p>
        <div className="mt-2">
          <ProgressBar value={progress / achievement.goal} tone={unlocked ? "ok" : "accent"} size="sm" label={`Progresso de ${achievement.title}`} />
        </div>
        <p className="mt-1 font-mono text-xs text-ink-3 tabular-nums">
          {unlocked ? "Concluída · " : ""}
          {progress}/{achievement.goal} · +{achievement.xp} XP
        </p>
      </div>
    </li>
  );
}
