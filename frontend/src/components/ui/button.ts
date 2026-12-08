// Classes dos botões num só lugar, para <button> e <Link> terem a mesma aparência
type Variant = "primary" | "secondary" | "quiet" | "danger";
type Size = "md" | "lg";

const base =
  "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-[background-color,border-color,color,transform] duration-150 ease-out active:scale-98 disabled:pointer-events-none disabled:opacity-60";

const variants: Record<Variant, string> = {
  primary: "bg-primary text-on-primary hover:bg-primary-hover",
  secondary: "border border-line-strong bg-card text-ink hover:border-ink-3 hover:bg-raised",
  quiet: "text-ink-2 hover:bg-raised hover:text-ink",
  // Ação que apaga: aparência diferente das neutras, para não ser confundida com elas (lei da semelhança)
  danger: "text-bad hover:bg-bad-bg",
};

const sizes: Record<Size, string> = {
  md: "h-9 px-4 text-sm pointer-coarse:h-11",
  lg: "h-11 px-5 text-body",
};

export function buttonClass(variant: Variant = "primary", size: Size = "md", extra = ""): string {
  return [base, variants[variant], sizes[size], extra].filter(Boolean).join(" ");
}
