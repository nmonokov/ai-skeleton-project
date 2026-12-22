export type Tile = { id: string; title: string; kind: string };

export type Days = 7 | 30 | 90;
export const PERIODS: Days[] = [7, 30, 90];

export type Day = { date: string; value: number };
export type Entry = { name: string; value: number };

export type Figures =
  | { kind: 'number'; value: number }
  | { kind: 'trend'; days: Day[]; total: number; change: number | null }
  | { kind: 'top'; entries: (Entry & { share: number | null })[] };

export const TOP_COUNT = 5;

export function formatNumber(value: number): string {
  return value.toLocaleString('en-US', { maximumFractionDigits: 0 });
}

export function formatPercent(share: number | null, sign: 'auto' | 'exceptZero' = 'auto'): string {
  if (share === null) return 'no comparison';
  return share.toLocaleString('en-US', { style: 'percent', maximumFractionDigits: 1, signDisplay: sign });
}

/** Turns the answer of the server into figures; throws if it is incomplete or of an unknown kind. */
export function readFigures(kind: string, answer: unknown): Figures {
  if (!isRecord(answer)) throw new Error('The answer is empty.');
  if (kind === 'number' && isNumber(answer.value)) return { kind, value: answer.value };
  if (kind === 'trend' && Array.isArray(answer.days) && answer.days.every(isDay)) return { kind, ...trend(answer.days) };
  if (kind === 'top' && Array.isArray(answer.entries) && answer.entries.every(isEntry) && isNumber(answer.total)) {
    return { kind, entries: ranking(answer.entries, answer.total) };
  }
  throw new Error('The answer cannot be shown.');
}

export function trend(both: Day[]) {
  const half = Math.floor(both.length / 2);
  const days = both.slice(half);
  const total = sum(days);
  const before = sum(both.slice(0, half));
  return { days, total, change: before === 0 ? null : (total - before) / before };
}

export function ranking(entries: Entry[], total: number) {
  return entries
    .toSorted((a, b) => b.value - a.value)
    .map((entry) => ({ ...entry, share: total === 0 ? null : entry.value / total }));
}

const sum = (days: Day[]) => days.reduce((total, day) => total + day.value, 0);
const isNumber = (value: unknown): value is number => Number.isFinite(value);
const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null;
const isDay = (value: unknown): value is Day => isRecord(value) && typeof value.date === 'string' && isNumber(value.value);
const isEntry = (value: unknown): value is Entry => isRecord(value) && typeof value.name === 'string' && isNumber(value.value);
