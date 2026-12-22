import type { Line } from "./types.ts"

export function lineAmount(line: any, lines: Line[]): number {
  if (line.kind === 'product') return line.count * line.price;
  if (line.kind === 'hours') return Math.round(line.hours * line.rate);
  const above = lines.slice(0, lines.indexOf(line)).reduce((sum, one) => sum + lineAmount(one, lines), 0);
  return -(above * line.percent) / 100;
}

export function formatCents(cents: number): string {
  return (cents / 100).toLocaleString("en-US", { style: "currency", currency: "EUR" })
}
