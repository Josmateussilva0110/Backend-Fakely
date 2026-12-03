import { Info } from "lucide-react";

/**
 * Aviso fixo do build de demonstração: quem recebe o link não pode achar que a verificação é ao vivo.
 * Fica dentro do cabeçalho (abaixo da área segura do iPhone) e, no celular, ocupa uma linha só.
 */
export function DemoBanner() {
  return (
    <div role="note" className="border-b border-line bg-raised px-5 py-2 text-meta text-ink-2">
      <p className="mx-auto flex max-w-5xl items-start justify-center gap-2 text-center">
        <Info size={16} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0 text-ink-3" />
        <span className="sm:hidden">Demonstração com análises gravadas</span>
        <span className="hidden sm:inline">
          Demonstração com análises reais gravadas. Não verifica textos novos: experimente a Copa do Mundo feminina
          de 2027, a ivermectina, a escuridão da Nasa ou Jensen Huang na Nvidia.
        </span>
      </p>
    </div>
  );
}
