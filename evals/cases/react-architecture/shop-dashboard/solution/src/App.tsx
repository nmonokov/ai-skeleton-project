import { useEffect, useState } from 'react';
import { getTiles } from './api.ts';
import { PERIODS, type Days, type Tile } from './model/tiles.ts';
import { TileCard } from './ui/TileCard.tsx';

export default function App() {
  const [tiles, setTiles] = useState<Tile[]>([]);
  const [round, setRound] = useState(0);
  const [days, setDays] = useState<Days>(30);
  const [hasFailed, setHasFailed] = useState(false);

  useEffect(() => {
    getTiles().then(setTiles, () => setHasFailed(true));
  }, []);

  return (
    <main>
      <header>
        <h1>Shops</h1>
        {PERIODS.map((period) => (
          <button key={period} aria-pressed={period === days} onClick={() => setDays(period)}>
            {period} days
          </button>
        ))}
        <button onClick={() => setRound(round + 1)}>Refresh</button>
      </header>
      {hasFailed ? <p role="alert">The dashboard could not be loaded.</p> : null}
      <div className="tiles">
        {tiles.map((tile) => (
          <TileCard key={tile.id} tile={tile} days={days} round={round} />
        ))}
      </div>
    </main>
  );
}
