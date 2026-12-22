import type { Invoice } from "./types.ts"

export async function loadInvoice(id: number): Promise<Invoice> {
  const response = await fetch(`/api/invoices/${id}`)
  return response.json()
}

export async function saveInvoice(invoice: Invoice): Promise<void> {
  await fetch(`/api/invoices/${invoice.id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(invoice),
  })
}
