import { Link } from "react-router";
import { ROUTES } from "../../../config/routes";
import { ProgressBar } from "../../../components/ui/ProgressBar";
import { useGame } from "../hooks/useGame";
import { nextAchievement } from "../lib/achievements";

/** A conquista mais perto de concluir: lembra o que ficou pela metade (efeito Zeigarnik) e mostra quanto falta. */
export function NextGoal() {
  const next = nextAchievement(useGame());
  if (!next) return null;
  const { achievement, progress } = next;
  const missing = achievement.goal - progress;

  return (
    <div className="mt-4 border-t border-line pt-3">
      <Link
        to={ROUTES.achievements}
        className="block rounded-lg px-3 py-2 text-left transition-colors duration-150 hover:bg-raised"
      >
        <div className="flex items-baseline justify-between gap-3 text-sm">
          <span className="text-ink">
            Próxima conquista: <span className="font-medium">{achievement.title}</span>
          </span>
          <span className="shrink-0 font-mono text-xs text-ink-3 tabular-nums">
            {progress}/{achievement.goal} · falta{missing > 1 ? "m" : ""} {missing}
          </span>
        </div>
        {/* A barra repete o que o texto já diz: fora do nome do link, que ficaria longo para o leitor de tela */}
        <div className="mt-2" aria-hidden="true">
          <ProgressBar value={progress / achievement.goal} size="sm" label={`Progresso de ${achievement.title}`} />
        </div>
        <p className="mt-1 text-xs text-ink-3">{achievement.description}</p>
      </Link>
    </div>
  );
}
