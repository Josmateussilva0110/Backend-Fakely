import { FileText, Link2 } from "lucide-react";
import { useId, useState, type FormEvent, type KeyboardEvent } from "react";
import { MAX_TEXT_LENGTH } from "../../../config/constants";
import { buttonClass } from "../../../components/ui/button";
import { ANALYSIS_EXAMPLES, type AnalysisExample } from "../data/examples";
import { parseAnalysisInput, type InputMode } from "../schemas/analysisForm";
import type { NewsAnalysisCreate } from "../types";

type Props = {
  onSubmit: (payload: NewsAnalysisCreate, mode: InputMode) => void;
  submitting: boolean;
  serverError: string | null;
};

const MODES: { mode: InputMode; label: string; icon: typeof FileText }[] = [
  { mode: "text", label: "Texto", icon: FileText },
  { mode: "url", label: "Link", icon: Link2 },
];

const fieldClass =
  "w-full rounded-lg border border-line-strong bg-page px-3 py-3 text-ink placeholder:text-ink-3 transition-colors duration-150 focus:border-accent aria-invalid:border-bad";

export function AnalysisForm({ onSubmit, submitting, serverError }: Props) {
  const [mode, setMode] = useState<InputMode>("text");
  const [values, setValues] = useState({ text: "", url: "" });
  const [error, setError] = useState<string | null>(null);
  const id = useId();
  const fieldId = `${id}-${mode}`;
  const errorId = `${id}-error`;
  const shownError = error ?? serverError;

  function submit(event?: FormEvent) {
    event?.preventDefault();
    const parsed = parseAnalysisInput(mode, values[mode]);
    if ("error" in parsed) {
      setError(parsed.error);
      return;
    }
    setError(null);
    onSubmit(parsed.data, mode);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) submit();
  }

  // Preenche o campo e envia direto; com o cache aquecido (veja data/examples.ts) a resposta é imediata
  function submitExample(example: AnalysisExample) {
    setMode("text");
    setValues((current) => ({ ...current, text: example.text }));
    const parsed = parseAnalysisInput("text", example.text);
    if ("error" in parsed) {
      setError(parsed.error);
      return;
    }
    setError(null);
    onSubmit(parsed.data, "text");
  }

  function selectMode(next: InputMode) {
    setMode(next);
    setError(null);
  }

  return (
    <form onSubmit={submit} noValidate className="rounded-2xl border border-line bg-card p-4 shadow-soft sm:p-5">
      <div role="group" aria-label="Tipo de conteúdo" className="mb-3 flex gap-1">
        {MODES.map(({ mode: item, label, icon: Icon }) => (
          <button
            key={item}
            type="button"
            aria-pressed={mode === item}
            onClick={() => selectMode(item)}
            className={`flex h-8 items-center gap-2 rounded-md px-3 pointer-coarse:h-11 text-sm transition-colors duration-150 ${
              mode === item ? "bg-raised font-medium text-ink" : "text-ink-2 hover:text-ink"
            }`}
          >
            <Icon size={16} strokeWidth={1.5} aria-hidden="true" className="text-ink-3" />
            {label}
          </button>
        ))}
      </div>

      <div>
        <label htmlFor={fieldId} className="sr-only">
          {mode === "text" ? "Texto da notícia ou mensagem" : "Link da notícia"}
        </label>
        {mode === "text" ? (
          <textarea
            id={fieldId}
            value={values.text}
            maxLength={MAX_TEXT_LENGTH}
            rows={5}
            placeholder="Cole a notícia ou a mensagem que você recebeu"
            aria-invalid={Boolean(shownError)}
            aria-describedby={`${errorId} ${id}-hint`}
            onChange={(event) => setValues((current) => ({ ...current, text: event.target.value }))}
            onKeyDown={handleKeyDown}
            className={`${fieldClass} min-h-32 resize-y`}
          />
        ) : (
          <input
            id={fieldId}
            type="url"
            inputMode="url"
            value={values.url}
            placeholder="https://exemplo.com/noticia"
            aria-invalid={Boolean(shownError)}
            aria-describedby={errorId}
            onChange={(event) => setValues((current) => ({ ...current, url: event.target.value }))}
            className={`${fieldClass} h-12`}
          />
        )}
      </div>

      {/* Altura reservada: a mensagem de erro não empurra os botões */}
      <p id={errorId} role="alert" className="mt-2 min-h-5 text-sm text-bad">
        {shownError}
      </p>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <p id={`${id}-hint`} className="font-mono text-xs text-ink-3 tabular-nums">
          {mode === "text" ? `${values.text.length.toLocaleString("pt-BR")} caracteres · Ctrl+Enter envia` : "Página de notícia pública"}
        </p>
        <div className="flex gap-2">
          <button
            type="button"
            className={buttonClass("quiet", "lg")}
            onClick={() => {
              setValues({ text: "", url: "" });
              setError(null);
            }}
          >
            Limpar
          </button>
          <button type="submit" disabled={submitting} className={buttonClass("primary", "lg")}>
            Analisar
          </button>
        </div>
      </div>

      <div
        role="group"
        aria-labelledby={`${id}-examples`}
        className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4"
      >
        <span id={`${id}-examples`} className="text-sm text-ink-3">
          Sem nada em mãos? Analise um exemplo:
        </span>
        {ANALYSIS_EXAMPLES.map((example) => (
          <button
            key={example.label}
            type="button"
            disabled={submitting}
            onClick={() => submitExample(example)}
            className={buttonClass("secondary", "md")}
          >
            {example.label}
          </button>
        ))}
      </div>
    </form>
  );
}
