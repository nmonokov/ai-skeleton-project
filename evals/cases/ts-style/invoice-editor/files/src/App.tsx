import { useEffect, useState } from "react"
import { loadInvoice, saveInvoice } from "./api.ts"
import { LineRow } from "./LineRow.tsx"
import type { Invoice, Line } from "./types.ts"

export default function App() {
  const [invoice, setInvoice] = useState<Invoice | null>(null)

  useEffect(() => {
    loadInvoice(7).then(setInvoice)
  }, [])

  if (!invoice) return <p>Loading...</p>

  function changeLine(position: number, line: Line) {
    if (!invoice) return
    setInvoice({ ...invoice, lines: invoice.lines.map((old, index) => (index === position ? line : old)) })
  }

  function addHours() {
    if (!invoice) return
    const line: Line = { id: crypto.randomUUID(), kind: "hours", text: "Work", hours: 1, rate: 6000 }
    setInvoice({ ...invoice, lines: [...invoice.lines, line] })
  }

  return (
    <main>
      <h1>
        Invoice {invoice.id} for {invoice.customer}
      </h1>
      <table>
        <tbody>
          {invoice.lines.map((line, index) => (
            <LineRow key={index} line={line} onChange={(changed) => changeLine(index, changed)} />
          ))}
        </tbody>
      </table>
      <button onClick={addHours}>Add hours</button>
      <button onClick={() => saveInvoice(invoice)}>Save</button>
    </main>
  )
}
