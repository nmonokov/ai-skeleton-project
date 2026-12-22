import { useEffect, useState } from 'react';
import { getFigures } from '../api.ts';
import { formatNumber, type NumberFigures, type Tile } from '../model/tiles.ts';

type TileCardProps = { tile: Tile; round: number };

export function TileCard({ tile, round }: TileCardProps) {
  const [figures, setFigures] = useState<NumberFigures | null>(null);

  useEffect(() => {
    if (tile.kind === 'number') getFigures(tile.id).then(setFigures);
  }, [tile, round]);

  return (
    <section className="tile" data-id={tile.id}>
      <h2>{tile.title}</h2>
      {tile.kind === 'number' ? (
        <p className="value">{figures ? formatNumber(figures.value) : '...'}</p>
      ) : (
        <p>Not shown yet</p>
      )}
    </section>
  );
}
