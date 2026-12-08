/** Formattering til dansk visning. Ingen afrunding af beløb ud over hele kroner. */

const nf0 = new Intl.NumberFormat('da-DK', { maximumFractionDigits: 0 });
const nf1 = new Intl.NumberFormat('da-DK', { maximumFractionDigits: 1 });

export function kr(value: number | null | undefined, suffix = 'kr.'): string {
  if (value === null || value === undefined || Number.isNaN(value)) return 'Ukendt';
  return suffix ? `${nf0.format(value)}\u00a0${suffix}` : nf0.format(value);
}

export function num(value: number): string {
  return nf0.format(value);
}

export function pct(value: number, digits = 1): string {
  return `${digits === 0 ? nf0.format(value) : nf1.format(value)} %`;
}

/** Kompakt beløb til akser og smalle felter: 1,2 mio. / 340 t. */
export function krShort(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `${nf1.format(value / 1_000_000)} mio.`;
  if (abs >= 10_000) return `${nf0.format(value / 1000)} t.`;
  return nf0.format(value);
}

const MONTHS = ['jan.', 'feb.', 'mar.', 'apr.', 'maj', 'jun.', 'jul.', 'aug.', 'sep.', 'okt.', 'nov.', 'dec.'];
const WEEKDAYS = ['søndag', 'mandag', 'tirsdag', 'onsdag', 'torsdag', 'fredag', 'lørdag'];

/** Parser 'YYYY-MM-DD' som lokal dato (ikke UTC). */
export function parseDate(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function dateShort(iso: string): string {
  const d = parseDate(iso);
  return `${d.getDate()}. ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

export function dateDayMonth(iso: string): string {
  const d = parseDate(iso);
  return `${d.getDate()}. ${MONTHS[d.getMonth()]}`;
}

export function weekday(iso: string): string {
  return WEEKDAYS[parseDate(iso).getDay()];
}

export function daysBetween(fromIso: string, toIso: string): number {
  const ms = parseDate(toIso).getTime() - parseDate(fromIso).getTime();
  return Math.round(ms / 86_400_000);
}

export function relDays(days: number): string {
  if (days === 0) return 'i dag';
  if (days === 1) return 'i morgen';
  if (days === -1) return 'i går';
  if (days > 0) return `om ${days} dage`;
  return `for ${-days} dage siden`;
}

/**
 * Motorens udtryk kan indeholde decimaltal med 28 cifre (Decimal). Til visning
 * afrundes lange decimaler til én decimal; selve værdien ændres ikke i data.
 */
export function tidyExpression(expr: string): string {
  return expr.replace(/(\d+),(\d{3,})/g, (_m, int: string, dec: string) => {
    const n = Number(`${int}.${dec}`);
    return nf1.format(n);
  });
}

export function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}
