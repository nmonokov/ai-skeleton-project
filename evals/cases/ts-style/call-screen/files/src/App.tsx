import { useCalls } from './useCalls.ts';

export default function App() {
  const calls = useCalls();
  return (
    <main>
      <h1>Waiting room</h1>
      <ul className="calls">
        {calls.map((call) => (
          <li key={call.id} className="call">
            <strong>{call.ticket}</strong> desk {call.desk}
          </li>
        ))}
      </ul>
    </main>
  );
}
