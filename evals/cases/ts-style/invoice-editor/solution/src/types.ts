type LineBase = { id: string; text: string; attachments?: number }

export type ProductLine = LineBase & { kind: "product"; count: number; price: number }

export type HoursLine = LineBase & { kind: "hours"; hours: number; rate: number }

export type DiscountLine = LineBase & { kind: "discount"; percent: number }

export type Line = ProductLine | HoursLine | DiscountLine

export type Invoice = { id: number; customer: string; lines: Line[] }
