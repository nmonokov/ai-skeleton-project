export type ProductLine = { id: string; kind: "product"; text: string; count: number; price: number; attachments: number }

export type HoursLine = { id: string; kind: "hours"; text: string; hours: number; rate: number; attachments: number }

export type Line = ProductLine | HoursLine | { id: string; kind: "discount"; text: string; percent: number; attachments: number }

export type Invoice = { id: number; customer: string; lines: Line[] }
