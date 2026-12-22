import { useState } from 'react';
import Home from './Home.jsx';

export default function App() {
  const [page, setPage] = useState('home');

  return (
    <>
      <header className="header">
        <button className={page === 'home' ? 'active' : ''} onClick={() => setPage('home')}>
          Home
        </button>
      </header>
      <main>{page === 'home' && <Home />}</main>
    </>
  );
}
