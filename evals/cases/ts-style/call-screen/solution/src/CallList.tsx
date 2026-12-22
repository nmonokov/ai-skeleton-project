import { useEffect, useState } from 'react';
import { formatAge, type Call } from './calls.ts';

const NEW_MS = 3000;

export function CallList({ calls }: { calls: Call[] }) {
  const now = useNow();
  return (
    <ul className="calls">
      {calls.map((call, position) => (
        <CallRow key={call.id} call={call} now={now} isNewest={position === 0} />
      ))}
    </ul>
  );
}

function CallRow({ call, now, isNewest }: { call: Call; now: number; isNewest: boolean }) {
  const [isFresh, setIsFresh] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setIsFresh(false), NEW_MS);
    return () => clearTimeout(timer);
  }, []);

  return (
    <li className={isNewest && isFresh ? 'call new' : 'call'}>
      <strong>{call.ticket}</strong> desk {call.desk} <small>{formatAge(call.at, now)}</small>
    </li>
  );
}

function useNow(): number {
  const [now, setNow] = useState(Date.now);

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  return now;
}
