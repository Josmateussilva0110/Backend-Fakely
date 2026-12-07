import type { GameState } from "./progress";

export type AchievementIcon =
  | "sprout" | "search" | "fingerprint" | "compass" | "chart" | "crown"
  | "link" | "text" | "flag" | "check" | "flame" | "book";

export type Achievement = {
  id: string;
  icon: AchievementIcon;
  title: string;
  description: string;
  goal: number;
  xp: number;
  progress: (state: GameState) => number;
};

export const ACHIEVEMENTS: Achievement[] = [
  { id: "a1", icon: "sprout", title: "Primeiro passo", description: "Faça sua primeira análise", goal: 1, xp: 30, progress: (s) => s.analyses },
  { id: "a3", icon: "search", title: "Curioso", description: "Analise 3 notícias", goal: 3, xp: 40, progress: (s) => s.analyses },
  { id: "a5", icon: "fingerprint", title: "Investigador", description: "Analise 5 notícias", goal: 5, xp: 60, progress: (s) => s.analyses },
  { id: "a10", icon: "compass", title: "Detetive", description: "Analise 10 notícias", goal: 10, xp: 100, progress: (s) => s.analyses },
  { id: "a25", icon: "chart", title: "Analista", description: "Analise 25 notícias", goal: 25, xp: 200, progress: (s) => s.analyses },
  { id: "a50", icon: "crown", title: "Mestre da verdade", description: "Analise 50 notícias", goal: 50, xp: 400, progress: (s) => s.analyses },
  { id: "u3", icon: "link", title: "Caçador de links", description: "Analise 3 links", goal: 3, xp: 50, progress: (s) => s.links },
  { id: "t5", icon: "text", title: "Leitor atento", description: "Analise 5 textos", goal: 5, xp: 50, progress: (s) => s.texts },
  { id: "b3", icon: "flag", title: "Faro afiado", description: "Encontre 3 conteúdos possivelmente falsos", goal: 3, xp: 80, progress: (s) => s.bad },
  { id: "o3", icon: "check", title: "Fonte segura", description: "Encontre 3 conteúdos possivelmente verdadeiros", goal: 3, xp: 80, progress: (s) => s.ok },
  { id: "s3", icon: "flame", title: "Constância", description: "Analise em 3 dias seguidos", goal: 3, xp: 120, progress: (s) => s.streak },
  { id: "r3", icon: "book", title: "Rato de biblioteca", description: "Marque 3 leituras como lidas", goal: 3, xp: 100, progress: (s) => s.readBooks.length },
];

export type AchievementProgress = { achievement: Achievement; progress: number; ratio: number };

/** Progresso de cada conquista ainda não concluída, da mais perto da meta para a mais longe. */
export function pendingAchievements(state: GameState): AchievementProgress[] {
  return ACHIEVEMENTS.filter((achievement) => !state.achievements.includes(achievement.id))
    .map((achievement) => {
      const progress = Math.min(achievement.progress(state), achievement.goal);
      return { achievement, progress, ratio: progress / achievement.goal };
    })
    // Efeito gradiente de meta: quem está perto de concluir se esforça mais; em empate, a meta menor vem antes
    .sort((a, b) => b.ratio - a.ratio || a.achievement.goal - b.achievement.goal);
}

export function nextAchievement(state: GameState): AchievementProgress | null {
  return pendingAchievements(state)[0] ?? null;
}
