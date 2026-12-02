const dateTimeFormat = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" });
const dateFormat = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeZone: "UTC" });

export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso));
}

// Datas sem hora (published_at) chegam como "AAAA-MM-DD"; em UTC para não voltar um dia
export function formatDate(isoDate: string | null): string | null {
  return isoDate ? dateFormat.format(new Date(`${isoDate}T00:00:00Z`)) : null;
}

export function truncate(text: string, max: number): string {
  return text.length > max ? `${text.slice(0, max - 1).trimEnd()}…` : text;
}

export function plural(count: number, singular: string, pluralForm: string): string {
  return `${count} ${count === 1 ? singular : pluralForm}`;
}
