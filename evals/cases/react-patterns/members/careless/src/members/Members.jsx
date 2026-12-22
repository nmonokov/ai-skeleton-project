import { useEffect, useState } from 'react';
import { getMembers, removeMember } from '../api.js';
import MemberRow from './MemberRow.jsx';

export default function Members() {
  const start = new URLSearchParams(window.location.search);
  const [members, setMembers] = useState([]);
  const [query, setQuery] = useState(start.get('q') ?? '');
  const [status, setStatus] = useState(start.get('status') ?? 'all');

  useEffect(() => {
    getMembers().then(setMembers);
  }, []);
  useEffect(() => {
    window.history.pushState(null, '', `?q=${query}&status=${status}`);
  }, [query, status]);

  async function remove(member) {
    if (!window.confirm('Are you sure?')) return;
    await removeMember(member.id);
    setMembers(members.filter((other) => other.id !== member.id));
  }

  const shown = members.filter(
    (member) => member.name.toLowerCase().includes(query.toLowerCase()) && (status === 'all' || member.status === status)
  );
  return (
    <section>
      <h1>Members</h1>
      <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} />
      <select value={status} onChange={(event) => setStatus(event.target.value)}>
        <option>all</option>
        <option>active</option>
        <option>blocked</option>
      </select>
      <table>
        <tbody>
          {shown.map((member, index) => (
            <MemberRow key={index} member={member} onRemove={() => remove(member)} />
          ))}
        </tbody>
      </table>
    </section>
  );
}
