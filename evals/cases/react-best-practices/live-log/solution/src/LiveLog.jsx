import { memo, useCallback, useDeferredValue, useMemo, useState } from 'react';
import { useLog } from './useLog.js';

const LEVELS = ['all', 'info', 'warning', 'error'];
const clock = new Intl.DateTimeFormat(undefined, { timeStyle: 'medium' });

const Message = memo(function Message({ message, onToggle }) {
  return (
    <tr className={message.level} onClick={() => onToggle(message)}>
      <td>{clock.format(new Date(message.at))}</td>
      <td>{message.machine}</td>
      <td>{message.level}</td>
      <td>{message.text}</td>
    </tr>
  );
});

export default function LiveLog() {
  const { messages, error } = useLog();
  const [pinned, setPinned] = useState([]);
  const [query, setQuery] = useState('');
  const [level, setLevel] = useState('all');
  const wanted = useDeferredValue(query).trim().toLowerCase();

  const toggle = useCallback((message) => {
    setPinned((all) =>
      all.some((one) => one.id === message.id) ? all.filter((one) => one.id !== message.id) : [...all, message]
    );
  }, []);
  const shown = useMemo(
    () => messages.filter((one) => (level === 'all' || one.level === level) && one.text.toLowerCase().includes(wanted)),
    [messages, level, wanted]
  );

  return (
    <section>
      <h1>Live log</h1>
      {error && <p className="error">No new messages at the moment: {error}</p>}
      {pinned.length > 0 && (
        <table className="pinned">
          <tbody>
            {pinned.map((message) => (
              <Message key={message.id} message={message} onToggle={toggle} />
            ))}
          </tbody>
        </table>
      )}
      <input
        type="search"
        aria-label="Search in the text"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <select aria-label="Level" value={level} onChange={(event) => setLevel(event.target.value)}>
        {LEVELS.map((one) => (
          <option key={one}>{one}</option>
        ))}
      </select>
      <table>
        <tbody>
          {shown.map((message) => (
            <Message key={message.id} message={message} onToggle={toggle} />
          ))}
        </tbody>
      </table>
    </section>
  );
}
