import { useEffect, useState } from 'react';
import { getFigures } from '../api.ts';
import { formatNumber, type Tile } from '../model/tiles.ts';

type TileCardProps = { tile: Tile; days: number; round: number };

export function TileCard({ tile, days, round }: TileCardProps) {
  const [figures, setFigures] = useState<any>(null);
  const [opened, setOpened] = useState<any>(null);

  useEffect(() => {
    getFigures(tile.id, days).then(setFigures);
  }, [tile, days, round]);

  return (
    <>
      <section className="tile" data-id={tile.id} onClick={() => getFigures(tile.id, days).then(setOpened)}>
        <h2>{tile.title}</h2>
        {figures ? <Figures kind={tile.kind} figures={figures} count={5} /> : '...'}
      </section>
      {opened && (
        <div className="dialog" role="dialog">
          <button onClick={() => setOpened(null)}>Close</button>
          <Figures kind={tile.kind} figures={opened} count={1000} />
          <table>
            <tbody>
              {(opened.days ? opened.days.slice(opened.days.length / 2) : opened.entries ?? [opened]).map((one: any, n: number) => (
                <tr key={n}><td>{one.date ?? one.name}</td><td>{one.value}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

function Figures({ kind, figures, count }: { kind: string; figures: any; count: number }) {
  if (kind === 'number') return <p className="value">{formatNumber(figures.value)}</p>;
  if (kind === 'trend') {
    const half = figures.days.length / 2;
    const add = (list: any[]) => list.reduce((sum, day) => sum + day.value, 0);
    const total = add(figures.days.slice(half));
    const before = add(figures.days.slice(0, half));
    return (
      <>
        <p className="value">{formatNumber(total)}</p>
        <p>{Math.round(((total - before) / before) * 100)} %</p>
        <svg viewBox="0 0 200 50"><polyline points={figures.days.slice(half).map((d: any, n: number) => `${n},${d.value}`).join(' ')} /></svg>
      </>
    );
  }
  return (
    <ol>
      {figures.entries.sort((a: any, b: any) => b.value - a.value).slice(0, count).map((entry: any) => (
        <li key={entry.name}>{entry.name} {entry.value} ({Math.round((entry.value / figures.total) * 100)} %)</li>
      ))}
    </ol>
  );
}
