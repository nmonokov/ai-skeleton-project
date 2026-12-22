import { useState } from 'react';
import Machines from './Machines.jsx';

export default function App() {
  const [page, setPage] = useState('machines');

  return (
    <>
      <header className="header">
        <button className={page === 'machines' ? 'active' : ''} onClick={() => setPage('machines')}>
          Machines
        </button>
      </header>
      <main>{page === 'machines' && <Machines />}</main>
    </>
  );
}
