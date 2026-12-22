import { formatNumber, formatPercent, TOP_COUNT, type Day, type Figures } from '../model/tiles.ts';

export function Summary({ figures }: { figures: Figures }) {
  switch (figures.kind) {
    case 'number':
      return <p className="value">{formatNumber(figures.value)}</p>;
    case 'trend':
      return (
        <>
          <p className="value">{formatNumber(figures.total)}</p>
          <p>{formatPercent(figures.change, 'exceptZero')}</p>
          <Line days={figures.days} />
        </>
      );
    case 'top':
      return <Entries entries={figures.entries.slice(0, TOP_COUNT)} />;
  }
}

export function Table({ figures }: { figures: Figures }) {
  switch (figures.kind) {
    case 'number':
      return <Rows rows={[['Value', formatNumber(figures.value)]]} />;
    case 'trend':
      return <Rows rows={figures.days.map((day) => [day.date, formatNumber(day.value)])} />;
    case 'top':
      return <Entries entries={figures.entries} />;
  }
}

function Entries({ entries }: { entries: Extract<Figures, { kind: 'top' }>['entries'] }) {
  return <Rows rows={entries.map((entry) => [entry.name, formatNumber(entry.value), formatPercent(entry.share)])} />;
}

function Rows({ rows }: { rows: string[][] }) {
  return (
    <table>
      <tbody>
        {rows.map((cells) => (
          <tr key={cells[0]}>
            {cells.map((cell, column) => (
              <td key={column}>{cell}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Line({ days }: { days: Day[] }) {
  const highest = Math.max(1, ...days.map((day) => day.value));
  const lowest = Math.min(0, ...days.map((day) => day.value));
  const points = days.map((day, position) => {
    const x = (200 * position) / Math.max(1, days.length - 1);
    return `${x},${50 - (50 * (day.value - lowest)) / (highest - lowest)}`;
  });
  return (
    <svg viewBox="0 0 200 50" aria-hidden="true">
      <polyline points={points.join(' ')} fill="none" stroke="currentColor" />
    </svg>
  );
}
