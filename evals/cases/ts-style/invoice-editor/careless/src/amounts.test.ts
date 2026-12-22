import assert from "node:assert/strict"
import { test } from "node:test"
import { formatCents, lineAmount } from "./amounts.ts"

test("a product line costs count times price", () => {
  assert.equal(lineAmount({ id: "a", kind: "product", text: "Paper", count: 3, price: 450 }, []), 1350)
})

test("parts of an hour are rounded to a cent", () => {
  assert.equal(lineAmount({ id: "a", kind: "hours", text: "Repair", hours: 1.25, rate: 3333 }, []), 4166)
})

test("cents become euros", () => {
  assert.equal(formatCents(123456), "€1,234.56")
})
