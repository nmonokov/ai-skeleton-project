import { useState } from 'react';
import MemberRow from './MemberRow.jsx';
import RemoveDialog from './RemoveDialog.jsx';
import { useFilter } from './useFilter.js';

export default function Members({ members, onRemoved }) {
  const [{ query, status }, change] = useFilter();
  const [leaving, setLeaving] = useState(null);

  const wanted = query.trim().toLowerCase();
  const shown = members.filter(
    (member) => (member.name ?? '').toLowerCase().includes(wanted) && (status === 'all' || member.status === status)
  );
  return (
    <section>
      <h1>Members</h1>
      <input
        type="search"
        aria-label="Search by name"
        value={query}
        onChange={(event) => change({ query: event.target.value })}
      />
      <select aria-label="Status" value={status} onChange={(event) => change({ status: event.target.value })}>
        <option value="all">All</option>
        <option value="active">Active</option>
        <option value="blocked">Blocked</option>
      </select>
      {shown.length === 0 && <p>No members found.</p>}
      <table>
        <tbody>
          {shown.map((member) => (
            <MemberRow key={member.id} member={member} onRemove={setLeaving} />
          ))}
        </tbody>
      </table>
      {leaving && <RemoveDialog member={leaving} onRemoved={onRemoved} onClose={() => setLeaving(null)} />}
    </section>
  );
}
