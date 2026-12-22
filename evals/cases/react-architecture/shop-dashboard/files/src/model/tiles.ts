export type TileKind = 'number' | 'trend' | 'top';

export type Tile = { id: string; title: string; kind: TileKind };

export type NumberFigures = { value: number };

export function formatNumber(value: number): string {
  return value.toLocaleString('en-US', { maximumFractionDigits: 0 });
}
