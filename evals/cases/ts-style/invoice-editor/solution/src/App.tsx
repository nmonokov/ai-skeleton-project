import { useEffect, useState } from "react"
import { formatCents, invoiceAmounts } from "./amounts.ts"
import { loadInvoice, saveInvoice } from "./api.ts"
import { LineRow } from "./LineRow.tsx"
import type { Invoice, Line } from "./types.ts"

export default function App() {
  const [invoice, setInvoice] = useState<Invoice | null>(null)
  const [saved, setSaved] = useState<Invoice | null>(null)
  const [problem, setProblem] = useState("")

  useEffect(() => {
    loadInvoice(7).then(
      (loaded) => {
        setInvoice(loaded)
        setSaved(loaded)
      },
      (error: Error) => setProblem(error.message)
    )
  }, [])

  if (!invoice) return <p>{problem || "Loading..."}</p>

  function changeLines(change: (lines: Line[]) => Line[]) {
    setInvoice((old) => {
      if (!old) return old
      const lines = change(old.lines)
      return lines === old.lines ? old : { ...old, lines }
    })
  }

  function moveLine(id: string, by: -1 | 1) {
    changeLines((lines) => {
      const from = lines.findIndex((line) => line.id === id)
      const to = from + by
      return lines[to] ? lines.with(from, lines[to]).with(to, lines[from]) : lines
    })
  }

  async function handleSave(sent: Invoice) {
    setProblem("")
    try {
      await saveInvoice(sent)
      setSaved(sent)
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The invoice could not be saved.")
    }
  }

  const { amounts, net, vat, total } = invoiceAmounts(invoice.lines)
  return (
    <main>
      <h1>
        Invoice {invoice.id} for {invoice.customer}
      </h1>
      <table>
        <tbody>
          {invoice.lines.map((line, index) => (
            <LineRow
              key={line.id}
              line={line}
              amount={amounts[index]}
              onChange={(changed) => changeLines((lines) => lines.map((old) => (old.id === changed.id ? changed : old)))}
              onMove={(by) => moveLine(line.id, by)}
              onRemove={() => changeLines((lines) => lines.filter((old) => old.id !== line.id))}
            />
          ))}
        </tbody>
      </table>
      <p>Net {formatCents(net)}</p>
      <p>VAT 20 % {formatCents(vat)}</p>
      <p>Total {formatCents(total)}</p>
      <button onClick={() => changeLines((lines) => [...lines, newLine("hours")])}>Add hours</button>
      <button onClick={() => changeLines((lines) => [...lines, newLine("discount")])}>Add discount</button>
      <button onClick={() => handleSave(invoice)}>Save</button>
      {invoice !== saved ? <p>Unsaved changes</p> : null}
      {problem ? <p role="alert">{problem}</p> : null}
    </main>
  )
}

function newLine(kind: "hours" | "discount"): Line {
  const id = crypto.randomUUID()
  if (kind === "hours") return { id, kind, text: "Work", hours: 1, rate: 6000 }
  return { id, kind, text: "Discount", percent: 10 }
}
