import { memo } from 'react';
import { split } from './search.js';

function TicketRow({ ticket, agent, query, selected, showAgents, onToggle }) {
  return (
    <tr className={selected ? 'selected' : ''}>
      <td>
        <input type="checkbox" checked={selected} onChange={() => onToggle(ticket.id)} />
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

export default memo(TicketRow);
