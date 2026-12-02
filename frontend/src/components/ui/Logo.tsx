// Lupa com visto: investigar e conferir. Lente no azul da marca, visto em dourado
export function LogoMark({ className = "size-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={className}>
      <circle cx="14" cy="14" r="9" fill="none" className="stroke-accent" strokeWidth="3" />
      <path d="M20.5 20.5 28 28" fill="none" className="stroke-accent" strokeWidth="3.5" strokeLinecap="round" />
      <path
        d="M10 14.2l2.8 2.8 5.2-5.6"
        fill="none"
        className="stroke-check"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
