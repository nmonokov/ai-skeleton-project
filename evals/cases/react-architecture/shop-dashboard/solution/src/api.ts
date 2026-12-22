import { readFigures, type Days, type Figures, type Tile } from './model/tiles.ts';

async function get(path: string, signal?: AbortSignal) {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

export const getTiles = (): Promise<Tile[]> => get('/api/tiles');

export async function getFigures(tile: Tile, days: Days, signal: AbortSignal): Promise<Figures> {
  return readFigures(tile.kind, await get(`/api/tiles/${tile.id}?days=${days}`, signal));
}
