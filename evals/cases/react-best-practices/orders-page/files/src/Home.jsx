import { useEffect, useState } from 'react';
import { getShop } from './api.js';

export default function Home() {
  const [shop, setShop] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    getShop().then(setShop, (reason) => setError(reason.message));
  }, []);

  if (error) return <p className="error">Could not load the shop: {error}</p>;
  if (!shop) return <p>Loading...</p>;
  return (
    <section>
      <h1>{shop.name}</h1>
      <p>Open {shop.hours}</p>
    </section>
  );
}
