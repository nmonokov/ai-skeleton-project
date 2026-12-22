import { useEffect, useState } from 'react';
import { getLog } from './api.js';

export default function LiveLog() {
  const [messages, setMessages] = useState([]);
  const [pinned, setPinned] = useState([]);
  const [query, setQuery] = useState('');
  const [level, setLevel] = useState('all');
  const last = messages.length ? messages[messages.length - 1].id : 0;

  useEffect(() => {
    const timer = setInterval(async () => {
      const more = await getLog(last);
      setMessages((all) => [...all, ...more].slice(-2000));
    }, 1000);
    return () => clearInterval(timer);
  }, [last]);

  const shown = messages.filter(
    (one) => new RegExp(query, 'i').test(one.text) && (level === 'all' || one.level === level)
  );
  const line = (one) => (
    <tr key={one.id} onClick={() => setPinned(pinned.includes(one) ? pinned.filter((p) => p !== one) : [...pinned, one])}>
      <td>{new Date(one.at).toLocaleTimeString()}</td>
      <td>{one.machine}</td>
      <td>{one.level}</td>
      <td>{one.text}</td>
    </tr>
  );
  return (
    <section>
      <table className="pinned">
        <tbody>{pinned.map(line)}</tbody>
      </table>
      <input type="search" value={query} onChange={(event) => setQuery(event.target.value)} />
      <select value={level} onChange={(event) => setLevel(event.target.value)}>
        {['all', 'info', 'warning', 'error'].map((one) => (
          <option key={one}>{one}</option>
        ))}
      </select>
      <table>
        <tbody>{shown.map(line)}</tbody>
      </table>
    </section>
  );
}
