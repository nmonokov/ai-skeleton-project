import type { Invoice } from "./types.ts"

export async function loadInvoice(id: number): Promise<Invoice> {
  const response = await fetch(`/api/invoices/${id}`)
  if (!response.ok) throw new Error("The invoice could not be loaded.")
  return response.json()
}

export async function saveInvoice(invoice: Invoice): Promise<void> {
  const response = await fetch(`/api/invoices/${invoice.id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(invoice),
  })
  if (response.status === 409) throw new Error("Not saved: the invoice was already sent to the customer.")
  if (!response.ok) throw new Error("The invoice could not be saved.")
}
