import type { Tone } from "../lib/labels";

// Mapa fechado de tom para classes: o valor da API nunca entra direto no className
export const TONE_PANEL: Record<Tone, string> = {
  ok: "bg-ok-bg",
  mid: "bg-mid-bg",
  bad: "bg-bad-bg",
};

export const TONE_TEXT: Record<Tone, string> = {
  ok: "text-ok",
  mid: "text-mid",
  bad: "text-bad",
};

export const TONE_FILL: Record<Tone, string> = {
  ok: "bg-ok",
  mid: "bg-mid",
  bad: "bg-bad",
};
