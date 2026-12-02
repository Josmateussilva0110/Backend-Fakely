type Props = { value: number; label: string; tone?: "accent" | "ok"; size?: "sm" | "md" };

const fill = { accent: "bg-accent", ok: "bg-ok" };
const height = { sm: "h-1.5", md: "h-2" };

/** Barra de progresso animada com scaleX (não anima largura). `value` vai de 0 a 1. */
export function ProgressBar({ value, label, tone = "accent", size = "md" }: Props) {
  const clamped = Math.min(Math.max(value, 0), 1);
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(clamped * 100)}
      className={`${height[size]} overflow-hidden rounded-full bg-raised`}
    >
      <div
        className={`h-full origin-left rounded-full ${fill[tone]} transition-transform duration-500 ease-out`}
        style={{ transform: `scaleX(${clamped})` }}
      />
    </div>
  );
}
