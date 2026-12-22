import { formatCents, lineAmount } from "./amounts.ts"
import { NumberField } from "./NumberField.tsx"
import type { Line } from "./types.ts"

type LineRowProps = { line: Line; onChange: (line: Line) => void }

export function LineRow({ line, onChange }: LineRowProps) {
  return (
    <tr>
      <td>
        <input aria-label="Text" value={line.text} onChange={(event) => onChange({ ...line, text: event.target.value })} />
      </td>
      <td>
        {line.kind === "product" ? (
          <>
            <NumberField label="Count" value={line.count} onChange={(count) => onChange({ ...line, count })} /> x{" "}
            {formatCents(line.price)}
          </>
        ) : (
          <>
            <NumberField label="Hours" value={line.hours} onChange={(hours) => onChange({ ...line, hours })} /> h x{" "}
            {formatCents(line.rate)}
          </>
        )}
      </td>
      <td className="amount">{formatCents(lineAmount(line))}</td>
    </tr>
  )
}
