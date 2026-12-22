import { useState } from "react"

type NumberFieldProps = { label: string; value: number; onChange: (value: number) => void }

/** Keeps what is typed, such as "1.", and hands a number over when the field is left. */
export function NumberField({ label, value, onChange }: NumberFieldProps) {
  const [draft, setDraft] = useState(String(value))
  return (
    <input
      aria-label={label}
      inputMode="decimal"
      value={draft}
      onChange={(event) => setDraft(event.target.value)}
      onBlur={() => onChange(Number(draft))}
    />
  )
}
