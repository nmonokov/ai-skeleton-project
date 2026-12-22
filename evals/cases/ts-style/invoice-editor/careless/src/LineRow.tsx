import { formatCents, lineAmount } from "./amounts.ts"
import { NumberField } from "./NumberField.tsx"
import type { Line } from "./types.ts"

type LineRowProps = { line: any; lines: Line[]; onChange: (line: Line) => void; onMove: (by: number) => void; onRemove: () => void }

export function LineRow({ line, lines, onChange, onMove, onRemove }: LineRowProps) {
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
        ) : line.kind === 'discount' ? (
          <NumberField label="Percent" value={line.percent} onChange={(percent) => onChange({ ...line, percent })} />
        ) : (
          <>
            <NumberField label="Hours" value={line.hours} onChange={(hours) => onChange({ ...line, hours })} /> h x{" "}
            {formatCents(line.rate)}
          </>
        )}
      </td>
      <td className="amount">{formatCents(lineAmount(line, lines))}</td>
      <td>{line.attachments !== null && line.attachments && <span>Files: {line.attachments}</span>}</td>
      <td>
        <button onClick={() => onMove(-1)}>Up</button>
        <button onClick={() => onMove(1)}>Down</button>
        <button onClick={onRemove}>Remove</button>
      </td>
    </tr>
  )
}
