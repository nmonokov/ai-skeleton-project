import { useEffect, useState } from 'react';
import { getMachines } from './api.js';

export default function Machines() {
  const [machines, setMachines] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    getMachines().then(setMachines, (reason) => setError(reason.message));
  }, []);

  if (error) return <p className="error">Could not load the machines: {error}</p>;
  if (!machines) return <p>Loading...</p>;
  return (
    <ul>
      {machines.map((machine) => (
        <li key={machine.id}>{machine.name}</li>
      ))}
    </ul>
  );
}
