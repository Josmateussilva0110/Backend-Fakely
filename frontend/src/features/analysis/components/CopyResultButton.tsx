import { Check, Copy } from "lucide-react";
import { useEffect, useState } from "react";
import { COPY_FEEDBACK_MS } from "../../../config/constants";
import { buttonClass } from "../../../components/ui/button";
import type { NewsAnalysis } from "../types";

type CopyState = "idle" | "copied" | "failed";

const LABELS: Record<CopyState, string> = { idle: "Copiar resultado", copied: "Copiado", failed: "Não foi possível copiar" };

function summaryText(analysis: NewsAnalysis): string {
  const confidence = analysis.result.confidence_label ? ` (confiança ${analysis.result.confidence_label.toLowerCase()})` : "";
  const claim = analysis.claim ? `\n“${analysis.claim}”` : "";
  return `Fakely: ${analysis.result.label}${confidence}${claim}\n${window.location.href}`;
}

export function CopyResultButton({ analysis }: { analysis: NewsAnalysis }) {
  const [state, setState] = useState<CopyState>("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = window.setTimeout(() => setState("idle"), COPY_FEEDBACK_MS);
    return () => window.clearTimeout(timer);
  }, [state]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(summaryText(analysis));
      setState("copied");
    } catch {
      setState("failed");
    }
  }

  const Icon = state === "copied" ? Check : Copy;
  return (
    <button type="button" onClick={copy} className={buttonClass("secondary", "lg")} aria-live="polite">
      <Icon size={16} strokeWidth={1.5} aria-hidden="true" />
      {LABELS[state]}
    </button>
  );
}
