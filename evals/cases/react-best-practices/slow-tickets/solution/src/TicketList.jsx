import { lazy, Suspense, useCallback, useDeferredValue, useMemo, useState } from 'react';
import { buildIndex } from './search.js';
import { readPrefs, writePrefs } from './prefs.js';
import { useNarrow } from './useNarrow.js';
import TicketRow from './TicketRow.jsx';

const ReportDialog = lazy(() => import('./ReportDialog.jsx'));

export default function TicketList({ tickets, agents }) {
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState(() => new Set());
  const [prefs, setPrefs] = useState(readPrefs);
  const [reportOpen, setReportOpen] = useState(false);
  const narrow = useNarrow();
  const wanted = useDeferredValue(query).trim();

  const agentsById = useMemo(() => new Map(agents.map((agent) => [agent.id, agent])), [agents]);
  const index = useMemo(() => buildIndex(tickets, agentsById), [tickets, agentsById]);
  const sorted = useMemo(
    () => [...tickets].sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt)),
    [tickets]
  );
  const shown = useMemo(
    () => sorted.filter((ticket) => index[ticket.id].includes(wanted.toLowerCase())),
    [sorted, index, wanted]
  );

  const toggle = useCallback((id) => {
    setSelected((current) => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  }, []);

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
          {shown.length} tickets, {selected.size} selected
        </span>
      </div>
      <table>
        <tbody>
          {shown.map((ticket) => (
            <TicketRow
              key={ticket.id}
              ticket={ticket}
              agent={agentsById.get(ticket.agentId)}
              query={wanted}
              selected={selected.has(ticket.id)}
              showAgents={prefs.showAgents}
              onToggle={toggle}
            />
          ))}
        </tbody>
      </table>
      {reportOpen && (
        <Suspense fallback={null}>
          <ReportDialog tickets={shown} onClose={() => setReportOpen(false)} />
        </Suspense>
      )}
    </main>
  );
}
