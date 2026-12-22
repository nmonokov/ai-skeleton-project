import type { Line } from "./types.ts"

/** The amount of a line in cents */
export function lineAmount(line: Line): number {
  if (line.kind === "product") return line.count * line.price
  return Math.round(line.hours * line.rate)
}

export function formatCents(cents: number): string {
  return (cents / 100).toLocaleString("en-US", { style: "currency", currency: "EUR" })
}
