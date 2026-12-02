// Marca plana: o F em azul e o ponto amarelo, que é o mesmo marca-texto da afirmação analisada
export function LogoMark({ className = "size-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={className}>
      <rect width="32" height="32" rx="8" className="fill-accent" />
      <path
        d="M11 24V9h10M11 16.5h7"
        fill="none"
        className="stroke-on-accent"
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="23" cy="23" r="2.75" className="fill-marker-solid" />
    </svg>
  );
}
