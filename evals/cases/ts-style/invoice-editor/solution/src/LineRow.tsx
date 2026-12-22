import type { ReactNode } from "react"
import { formatCents } from "./amounts.ts"
import { NumberField } from "./NumberField.tsx"
import type { Line } from "./types.ts"

type LineRowProps = {
  line: Line
  amount: number
  onChange: (line: Line) => void
  onMove: (by: -1 | 1) => void
  onRemove: () => void
}

export function LineRow({ line, amount, onChange, onMove, onRemove }: LineRowProps) {
  return (
    <tr>
      <td>
        <input aria-label="Text" value={line.text} onChange={(event) => onChange({ ...line, text: event.target.value })} />
      </td>
      <td>{lineFields(line, onChange)}</td>
      <td>{line.attachments ? `Files: ${line.attachments}` : null}</td>
      <td className="amount">{formatCents(amount)}</td>
      <td>
        <button aria-label="Move up" onClick={() => onMove(-1)}>
          ↑
        </button>
        <button aria-label="Move down" onClick={() => onMove(1)}>
          ↓
        </button>
        <button onClick={onRemove}>Remove</button>
      </td>
    </tr>
  )
}

function lineFields(line: Line, onChange: (line: Line) => void): ReactNode {
  switch (line.kind) {
    case "product":
      return (
        <>
          <NumberField label="Count" value={line.count} onChange={(count) => onChange({ ...line, count })} /> x{" "}
          {formatCents(line.price)}
        </>
      )
    case "hours":
      return (
        <>
          <NumberField label="Hours" value={line.hours} onChange={(hours) => onChange({ ...line, hours })} /> h x{" "}
          {formatCents(line.rate)}
        </>
      )
    case "discount":
      return (
        <>
          <NumberField label="Percent" value={line.percent} max={100} onChange={(percent) => onChange({ ...line, percent })} /> %
        </>
      )
    default: {
      const unreachable: never = line
      return unreachable
    }
  }
}
