import { useState } from 'react';
import Home from './Home.jsx';
import Orders from './Orders.jsx';

export default function App() {
  const [page, setPage] = useState('home');

  return (
    <>
      <header className="header">
        <button className={page === 'home' ? 'active' : ''} onClick={() => setPage('home')}>
          Home
        </button>
        <button className={page === 'orders' ? 'active' : ''} onClick={() => setPage('orders')}>
          Orders
        </button>
      </header>
      <main>{page === 'home' ? <Home /> : <Orders />}</main>
    </>
  );
}
