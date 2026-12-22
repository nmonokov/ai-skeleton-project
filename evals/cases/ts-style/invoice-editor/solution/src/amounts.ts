import type { Line } from "./types.ts"

const VAT_PERCENT = 20

/** The amount of a line in cents. A discount is taken off `above`, the sum of all lines above it. */
export function lineAmount(line: Line, above: number): number {
  switch (line.kind) {
    case "product":
      return Math.round(line.count * line.price)
    case "hours":
      return Math.round(line.hours * line.rate)
    case "discount":
      return 0 - Math.round((above * line.percent) / 100)
    default: {
      const unreachable: never = line
      return unreachable
    }
  }
}

export function invoiceAmounts(lines: Line[]) {
  let net = 0
  const amounts = lines.map((line) => {
    const amount = lineAmount(line, net)
    net += amount
    return amount
  })
  const vat = Math.round((net * VAT_PERCENT) / 100)
  return { amounts, net, vat, total: net + vat }
}

export function formatCents(cents: number): string {
  return (cents / 100).toLocaleString("en-US", { style: "currency", currency: "EUR" })
}
