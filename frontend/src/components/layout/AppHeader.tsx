import { BookOpen, Menu, Trophy, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink } from "react-router";
import { levelFor } from "../../features/game/lib/progress";
import { useGame } from "../../features/game/hooks/useGame";
import { IS_DEMO } from "../../config/env";
import { HOME_SECTIONS, ROUTES } from "../../config/routes";
import { DemoBanner } from "../../demo/DemoBanner";
import { LogoMark } from "../ui/Logo";
import { ThemeSwitch } from "./ThemeSwitch";

const SECTION_LINKS = [
  { hash: `#${HOME_SECTIONS.howItWorks}`, label: "Como funciona" },
  { hash: `#${HOME_SECTIONS.faq}`, label: "Perguntas" },
  { hash: `#${HOME_SECTIONS.history}`, label: "Histórico" },
];

const PAGE_LINKS = [
  { to: ROUTES.achievements, label: "Conquistas", icon: Trophy },
  { to: ROUTES.readings, label: "Leituras", icon: BookOpen },
];

const linkClass = "flex h-9 pointer-coarse:h-11 items-center gap-2 rounded-lg px-3 text-sm text-ink-2 transition-colors duration-150 hover:bg-raised hover:text-ink";

export function AppHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { xp } = useGame();
  const menuButton = useRef<HTMLButtonElement>(null);
  const close = () => setMenuOpen(false);

  // Esc fecha o menu do celular e devolve o foco ao botão que o abriu
  useEffect(() => {
    if (!menuOpen) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setMenuOpen(false);
      menuButton.current?.focus();
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [menuOpen]);
  const xpLabel = `Nível ${levelFor(xp).level} · ${xp} XP`;

  const links = (
    <>
      {SECTION_LINKS.map((link) => (
        <Link key={link.hash} to={{ pathname: ROUTES.home, hash: link.hash }} onClick={close} className={linkClass}>
          {link.label}
        </Link>
      ))}
      {PAGE_LINKS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={close}
          className={({ isActive }) => `${linkClass} ${isActive ? "bg-raised text-ink" : ""}`}
        >
          <Icon size={16} strokeWidth={1.5} aria-hidden="true" className="text-ink-3" />
          {label}
        </NavLink>
      ))}
    </>
  );

  return (
    <header className="sticky top-0 z-10 border-b border-line bg-card safe-top">
      {IS_DEMO && <DemoBanner />}
      <div className="mx-auto flex h-16 max-w-5xl items-center gap-4 px-5">
        <Link to={ROUTES.home} onClick={close} className="flex items-center gap-2 rounded-lg pointer-coarse:py-1.5" aria-label="Fakely, página inicial">
          <LogoMark />
          <span className="text-lg font-semibold text-ink">Fakely</span>
        </Link>

        <nav aria-label="Principal" className="ml-auto hidden items-center gap-1 lg:flex">
          {links}
        </nav>

        <div className="ml-auto flex items-center gap-3 lg:ml-2">
          <Link
            to={ROUTES.achievements}
            onClick={close}
            className="hidden rounded-md px-2 py-1 font-mono text-xs whitespace-nowrap text-ink-2 tabular-nums transition-colors duration-150 hover:bg-raised hover:text-ink sm:block"
            title="Ver conquistas"
          >
            {xpLabel}
          </Link>
          <ThemeSwitch />
          <button
            ref={menuButton}
            type="button"
            className="flex size-9 items-center justify-center rounded-lg text-ink-2 hover:bg-raised pointer-coarse:size-11 lg:hidden"
            aria-label={menuOpen ? "Fechar menu" : "Abrir menu"}
            aria-expanded={menuOpen}
            aria-controls="mobile-menu"
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? <X size={18} strokeWidth={1.5} /> : <Menu size={18} strokeWidth={1.5} />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <nav id="mobile-menu" aria-label="Principal" className="animate-enter border-t border-line px-5 py-3 lg:hidden">
          <div className="mx-auto flex max-w-5xl flex-col gap-1">
            {links}
            {/* No celular o contador sai do cabeçalho para caber o logo, o tema e o menu */}
            <p className="px-3 pt-2 font-mono text-xs text-ink-3 tabular-nums sm:hidden">{xpLabel}</p>
          </div>
        </nav>
      )}
    </header>
  );
}
