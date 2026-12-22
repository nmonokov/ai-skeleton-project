import { useEffect, useState } from 'react';
import { getAgents, getMe, getTickets } from './api.js';
import TicketList from './TicketList.jsx';

export default function App() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  async function load() {
    try {
      const me = await getMe();
      const agents = await getAgents();
      const tickets = await getTickets();
      setData({ me, agents, tickets });
    } catch (reason) {
      setError(reason.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  if (error) return <p className="error">Could not load the tickets: {error}</p>;
  if (!data) return <p>Loading...</p>;
  return (
    <>
      <header className="header">
        Support desk <span>{data.me.name}</span>
        <button onClick={load}>Refresh</button>
      </header>
      <TicketList tickets={data.tickets} agents={data.agents} />
    </>
  );
}
