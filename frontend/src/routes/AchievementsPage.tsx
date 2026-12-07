import { Link } from "react-router";
import { ROUTES } from "../config/routes";
import { buttonClass } from "../components/ui/button";
import { SectionHeading } from "../components/ui/SectionHeading";
import { AchievementCard } from "../features/game/components/AchievementCard";
import { LevelPanel } from "../features/game/components/LevelPanel";
import { StatsGrid } from "../features/game/components/StatsGrid";
import { resetGame, useGame } from "../features/game/hooks/useGame";
import { ACHIEVEMENTS, pendingAchievements } from "../features/game/lib/achievements";
import { useDocumentTitle } from "../lib/useDocumentTitle";

export function AchievementsPage() {
  useDocumentTitle("Conquistas");
  const state = useGame();
  const pending = pendingAchievements(state);
  const done = ACHIEVEMENTS.filter((achievement) => state.achievements.includes(achievement.id));

  function confirmReset() {
    if (window.confirm("Zerar todo o seu progresso? XP, conquistas e leituras marcadas voltam ao início.")) resetGame();
  }

  return (
    <>
      <LevelPanel xp={state.xp} />
      <section aria-labelledby="stats-title" className="mt-16">
        <SectionHeading id="stats-title" title="Estatísticas" />
        <StatsGrid state={state} />
      </section>
      <section aria-labelledby="achievements-title" className="mt-16">
        <SectionHeading
          id="achievements-title"
          title="Conquistas"
          meta={`${state.achievements.length} de ${ACHIEVEMENTS.length}`}
        />
        {/* Em blocos menores (lei de Miller): primeiro o que falta, da mais perto para a mais longe (gradiente de meta) */}
        {pending.length > 0 && (
          <>
            <h3 className="mb-3 text-sm font-medium text-ink-2">Em andamento</h3>
            <ul className="grid gap-3 md:grid-cols-2">
              {pending.map(({ achievement }, index) => (
                <AchievementCard key={achievement.id} achievement={achievement} state={state} next={index === 0} />
              ))}
            </ul>
          </>
        )}
        {done.length > 0 && (
          <>
            <h3 className="mt-8 mb-3 text-sm font-medium text-ink-2">Concluídas</h3>
            <ul className="grid gap-3 md:grid-cols-2">
              {done.map((achievement) => (
                <AchievementCard key={achievement.id} achievement={achievement} state={state} />
              ))}
            </ul>
          </>
        )}
      </section>
      <div className="mt-12 flex justify-center">
        <Link to={ROUTES.home} className={buttonClass("primary", "lg")}>
          Fazer uma análise
        </Link>
      </div>
      {/* A ação que apaga tudo fica longe da principal e com outra aparência (proximidade, Murphy) */}
      <div className="mt-16 flex justify-center border-t border-line pt-6">
        <button type="button" onClick={confirmReset} className={buttonClass("danger", "md")}>
          Zerar progresso
        </button>
      </div>
    </>
  );
}
