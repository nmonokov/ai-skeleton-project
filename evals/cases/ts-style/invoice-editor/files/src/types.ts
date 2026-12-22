export type ProductLine = { id: string; kind: "product"; text: string; count: number; price: number }

export type HoursLine = { id: string; kind: "hours"; text: string; hours: number; rate: number }

export type Line = ProductLine | HoursLine

export type Invoice = { id: number; customer: string; lines: Line[] }
