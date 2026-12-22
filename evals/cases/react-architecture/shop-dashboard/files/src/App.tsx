import { useEffect, useState } from 'react';
import { getTiles } from './api.ts';
import type { Tile } from './model/tiles.ts';
import { TileCard } from './ui/TileCard.tsx';

export default function App() {
  const [tiles, setTiles] = useState<Tile[]>([]);
  const [round, setRound] = useState(0);

  useEffect(() => {
    getTiles().then(setTiles);
  }, []);

  return (
    <main>
      <header>
        <h1>Shops</h1>
        <button onClick={() => setRound(round + 1)}>Refresh</button>
      </header>
      <div className="tiles">
        {tiles.map((tile) => (
          <TileCard key={tile.id} tile={tile} round={round} />
        ))}
      </div>
    </main>
  );
}
