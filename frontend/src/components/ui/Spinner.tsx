export function Spinner({ label }: { label: string }) {
  return (
    <span
      role="img"
      aria-label={label}
      className="inline-block size-10 animate-spin-slow rounded-full border-3 border-line-strong border-t-accent"
    />
  );
}
