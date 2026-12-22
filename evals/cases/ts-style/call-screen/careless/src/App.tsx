import { useEffect, useState } from 'react';
import { useCalls } from './useCalls.ts';

function ago(at: number) {
  const seconds = Math.round((Date.now() - at) / 1000);
  return seconds < 60 ? `${seconds} s ago` : `${Math.round(seconds / 60)} min ago`;
}

export default function App() {
  const [rooms, setRooms] = useState<any[]>([]);
  const [room, setRoom] = useState('');
  const [, tick] = useState(0);
  const { calls, waiting, closed, fresh } = useCalls(room);

  useEffect(() => {
    fetch('/api/rooms').then((r) => r.json()).then((list) => { setRooms(list); setRoom(list[0].id); });
    setInterval(() => tick((n) => n + 1), 1000);
  }, []);

  document.title = `(${waiting}) Waiting room`.replace('(0) ', '');
  return (
    <main>
      <h1>Waiting room</h1>
      <select value={room} onChange={(event) => setRoom(event.target.value)}>
        {rooms.map((one) => <option key={one.id} value={one.id}>{one.name}</option>)}
      </select>
      <p>{waiting} waiting</p>
      <ul className="calls">
        {calls.map((call) => (
          <li key={call.id} className={call.id === fresh ? 'call new' : 'call'}>
            <strong>{call.ticket}</strong> desk {call.desk} {ago(call.at)}
          </li>
        ))}
      </ul>
      {closed.map((one, n) => <p key={n}>Desk {one.desk} closed: {one.reason}</p>)}
    </main>
  );
}
