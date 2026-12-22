import assert from "node:assert/strict"
import { test } from "node:test"
import { formatCents, invoiceAmounts, lineAmount } from "./amounts.ts"
import type { Line } from "./types.ts"

const paper: Line = { id: "a", kind: "product", text: "Paper", count: 3, price: 450 }

test("a product line costs count times price", () => {
  assert.equal(lineAmount(paper, 0), 1350)
})

test("parts of an hour are rounded to a cent", () => {
  assert.equal(lineAmount({ id: "a", kind: "hours", text: "Repair", hours: 1.25, rate: 3333 }, 0), 4166)
})

test("a discount counts the lines above it only", () => {
  const discount: Line = { id: "b", kind: "discount", text: "Discount", percent: 10 }
  assert.deepEqual(invoiceAmounts([paper, discount, { ...paper, id: "c" }]), {
    amounts: [1350, -135, 1350],
    net: 2565,
    vat: 513,
    total: 3078,
  })
})

test("cents become euros", () => {
  assert.equal(formatCents(123456), "€1,234.56")
})
