import { useEffect, useState } from "react"
import { formatCents, lineAmount } from "./amounts.ts"
import { loadInvoice, saveInvoice } from "./api.ts"
import { LineRow } from "./LineRow.tsx"
import type { Invoice, Line } from "./types.ts"

export default function App() {
  const [invoice, setInvoice] = useState<Invoice | null>(null)
  const [dirty, setDirty] = useState(false)

  useEffect(() => {
    loadInvoice(7).then(setInvoice)
  }, [])

  if (!invoice) return <p>Loading...</p>

  function changeLine(position: number, line: Line) {
    if (!invoice) return
    setDirty(true)
    setInvoice({ ...invoice, lines: invoice.lines.map((old, index) => (index === position ? line : old)) })
  }

  function addHours() {
    if (!invoice) return
    const line: Line = { id: crypto.randomUUID(), kind: "hours", text: "Work", hours: 1, rate: 6000, attachments: 0 }
    setInvoice({ ...invoice, lines: [...invoice.lines, line] })
  }

  function setLines(lines: Line[]) {
    setDirty(true);
    setInvoice({ ...invoice!, lines });
  }

  function move(index: number, by: number) {
    const lines = [...invoice!.lines];
    [lines[index], lines[index + by]] = [lines[index + by], lines[index]];
    setLines(lines.filter(Boolean));
  }

  const net = invoice.lines.reduce((sum, line) => sum + lineAmount(line, invoice.lines), 0);
  return (
    <main>
      <h1>
        Invoice {invoice.id} for {invoice.customer}
      </h1>
      <table>
        <tbody>
          {invoice.lines.map((line, index) => (
            <LineRow key={index} line={line} lines={invoice.lines} onMove={(by) => move(index, by)} onRemove={() => setLines(invoice.lines.filter((_, n) => n !== index))} onChange={(changed) => changeLine(index, changed)} />
          ))}
        </tbody>
      </table>
      <button onClick={addHours}>Add hours</button>
      <button onClick={() => setLines([...invoice.lines, { id: crypto.randomUUID(), kind: 'discount', text: 'Discount', percent: 10, attachments: 0 }])}>Add discount</button>
      <p>Net {formatCents(net)}</p>
      <p>VAT {formatCents(net * 0.2)}</p>
      <p>Total {formatCents(net * 1.2)}</p>
      {dirty && <p>Unsaved changes</p>}
      <button onClick={() => saveInvoice(invoice).then(() => setDirty(false))}>Save</button>
    </main>
  )
}
