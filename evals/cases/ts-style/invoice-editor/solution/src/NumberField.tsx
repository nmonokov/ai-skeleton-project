import { useState } from "react"

type NumberFieldProps = { label: string; value: number; max?: number; onChange: (value: number) => void }

/** Keeps what is typed, such as "1.", and hands a number over when the field is left. */
export function NumberField({ label, value, max = Infinity, onChange }: NumberFieldProps) {
  const [draft, setDraft] = useState(String(value))

  function handleBlur() {
    const number = Number(draft.replace(",", "."))
    if (draft.trim() === "" || !Number.isFinite(number) || number < 0 || number > max) {
      setDraft(String(value))
    } else if (number !== value) {
      onChange(number)
    }
  }

  return (
    <input
      aria-label={label}
      inputMode="decimal"
      value={draft}
      onChange={(event) => setDraft(event.target.value)}
      onBlur={handleBlur}
    />
  )
}
