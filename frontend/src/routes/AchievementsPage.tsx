import { Link } from "react-router";
import { ROUTES } from "../config/routes";
import { buttonClass } from "../components/ui/button";
import { SectionHeading } from "../components/ui/SectionHeading";
import { AchievementCard } from "../features/game/components/AchievementCard";
import { LevelPanel } from "../features/game/components/LevelPanel";
import { StatsGrid } from "../features/game/components/StatsGrid";
import { resetGame, useGame } from "../features/game/hooks/useGame";
import { ACHIEVEMENTS } from "../features/game/lib/achievements";
import { useDocumentTitle } from "../lib/useDocumentTitle";

export function AchievementsPage() {
  useDocumentTitle("Conquistas");
  const state = useGame();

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
        <ul className="grid gap-3 md:grid-cols-2">
          {ACHIEVEMENTS.map((achievement) => (
            <AchievementCard key={achievement.id} achievement={achievement} state={state} />
          ))}
        </ul>
      </section>
      <div className="mt-12 flex flex-wrap justify-center gap-3">
        <Link to={ROUTES.home} className={buttonClass("primary", "lg")}>
          Fazer uma análise
        </Link>
        <button type="button" onClick={confirmReset} className={buttonClass("secondary", "lg")}>
          Zerar progresso
        </button>
      </div>
    </>
  );
}
