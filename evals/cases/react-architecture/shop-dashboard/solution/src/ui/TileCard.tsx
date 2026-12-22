import { useState } from 'react';
import type { Days, Tile } from '../model/tiles.ts';
import { Summary, Table } from './FiguresView.tsx';
import { TileDialog } from './TileDialog.tsx';
import { useFigures } from './useFigures.ts';

type TileCardProps = { tile: Tile; days: Days; round: number };

export function TileCard({ tile, days, round }: TileCardProps) {
  const load = useFigures(tile, days, round);
  const [isOpen, setIsOpen] = useState(false);
  const summary = load.state === 'ready' ? <Summary figures={load.figures} /> : <p>{TEXTS[load.state]}</p>;
  return (
    <>
      <section className="tile" data-id={tile.id} onClick={() => setIsOpen(true)}>
        <h2>
          <button className="open">{tile.title}</button>
        </h2>
        {summary}
      </section>
      {isOpen ? (
        <TileDialog title={tile.title} onClose={() => setIsOpen(false)}>
          {summary}
          {load.state === 'ready' ? <Table figures={load.figures} /> : null}
        </TileDialog>
      ) : null}
    </>
  );
}

const TEXTS = { loading: 'Loading...', failed: 'These figures could not be loaded.' };
