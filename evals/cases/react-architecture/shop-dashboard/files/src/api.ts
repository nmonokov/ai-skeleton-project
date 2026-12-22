import type { NumberFigures, Tile } from './model/tiles.ts';

async function get<Answer>(path: string): Promise<Answer> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return response.json();
}

export const getTiles = () => get<Tile[]>('/api/tiles');

export const getFigures = (id: string) => get<NumberFigures>(`/api/tiles/${id}?days=30`);
