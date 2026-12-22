import { readPrefs } from './prefs.js';
import { split } from './search.js';

export default function TicketRow({ ticket, agent, query, selected, onToggle }) {
  const { showAgents } = readPrefs();

  return (
    <tr className={selected ? 'selected' : ''}>
      <td>
        <input type="checkbox" checked={selected} onChange={onToggle} />
      </td>
      <td>
        {split(ticket.title, query).map((piece, position) =>
          piece.found ? <mark key={position}>{piece.text}</mark> : piece.text
        )}
      </td>
      {showAgents && <td className="agent">{agent ? agent.name : 'nobody'}</td>}
      <td>{new Date(ticket.updatedAt).toLocaleString('en-GB', { timeZone: 'UTC' })}</td>
    </tr>
  );
}
