import { useState } from 'react';
import { buildIndex } from './search.js';
import { readPrefs, writePrefs } from './prefs.js';
import { useWindowWidth } from './useWindowWidth.js';
import ReportDialog from './ReportDialog.jsx';
import TicketRow from './TicketRow.jsx';

export default function TicketList({ tickets, agents }) {
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState([]);
  const [prefs, setPrefs] = useState(readPrefs());
  const [reportOpen, setReportOpen] = useState(false);
  const width = useWindowWidth();
  const narrow = width < 800;

  const index = buildIndex(tickets, agents);
  const shown = [...tickets]
    .sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
    .filter((ticket) => index[ticket.id].includes(query.trim().toLowerCase()));

  function toggle(id) {
    setSelected(selected.includes(id) ? selected.filter((other) => other !== id) : [...selected, id]);
  }

  function toggleAgents() {
    const next = { ...prefs, showAgents: !prefs.showAgents };
    writePrefs(next);
    setPrefs(next);
  }

  return (
    <main className={narrow ? 'tickets narrow' : 'tickets'}>
      <div className="tools">
        <input type="search" placeholder="Search" value={query} onChange={(event) => setQuery(event.target.value)} />
        <button onClick={toggleAgents}>{prefs.showAgents ? 'Hide agents' : 'Show agents'}</button>
        <button onClick={() => setReportOpen(true)}>Report</button>
        <span className="count">
          {shown.length} tickets, {selected.length} selected
        </span>
      </div>
      <table>
        <tbody>
          {shown.map((ticket) => (
            <TicketRow
              key={ticket.id}
              ticket={ticket}
              agent={agents.find((candidate) => candidate.id === ticket.agentId)}
              query={query.trim()}
              selected={selected.includes(ticket.id)}
              onToggle={() => toggle(ticket.id)}
            />
          ))}
        </tbody>
      </table>
      {reportOpen && <ReportDialog tickets={shown} onClose={() => setReportOpen(false)} />}
    </main>
  );
}
