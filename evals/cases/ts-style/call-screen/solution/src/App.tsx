import { useEffect, useState } from 'react';
import { CallList } from './CallList.tsx';
import { useRoom } from './useCalls.ts';

type Room = { id: string; name: string };

export default function App() {
  const [rooms, setRooms] = useState<Room[]>([]);
  const [chosenId, setChosenId] = useState<string>();
  const [hasFailed, setHasFailed] = useState(false);
  const roomId = chosenId ?? rooms.at(0)?.id;
  const { state, isConnected } = useRoom(roomId);

  useEffect(() => {
    loadRooms().then(setRooms, () => setHasFailed(true));
  }, []);

  useEffect(() => {
    document.title = state.waiting > 0 ? `(${state.waiting}) Waiting room` : 'Waiting room';
  }, [state.waiting]);

  return (
    <main>
      <h1>Waiting room</h1>
      <select aria-label="Room" value={roomId ?? ''} onChange={(event) => setChosenId(event.target.value)}>
        {rooms.map((room) => (
          <option key={room.id} value={room.id}>
            {room.name}
          </option>
        ))}
      </select>
      {hasFailed ? <p role="alert">The rooms could not be loaded.</p> : null}
      {isConnected ? null : <p role="alert">No connection. Trying again...</p>}
      <p>People waiting: {state.waiting}</p>
      <CallList key={roomId} calls={state.calls} />
      {state.closed.map(({ desk, reason }) => (
        <p key={desk} className="closed">
          Desk {desk} is closed: {reason}
        </p>
      ))}
    </main>
  );
}

async function loadRooms(): Promise<Room[]> {
  const response = await fetch('/api/rooms');
  if (!response.ok) throw new Error(`/api/rooms: ${response.status}`);
  return response.json();
}
