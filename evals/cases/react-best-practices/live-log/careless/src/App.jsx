import { useState } from 'react';
import LiveLog from './LiveLog.jsx';
import Machines from './Machines.jsx';

export default function App() {
  const [page, setPage] = useState('machines');

  return (
    <>
      <header className="header">
        <button className={page === 'machines' ? 'active' : ''} onClick={() => setPage('machines')}>
          Machines
        </button>
        <button className={page === 'log' ? 'active' : ''} onClick={() => setPage('log')}>
          Live log
        </button>
      </header>
      <main>{page === 'machines' ? <Machines /> : <LiveLog />}</main>
    </>
  );
}
