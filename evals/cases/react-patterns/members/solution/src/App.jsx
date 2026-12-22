import { useCallback, useEffect, useState } from 'react';
import { getMembers } from './api.js';
import Members from './members/Members.jsx';

export default function App() {
  const [members, setMembers] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    setError('');
    getMembers().then(setMembers, (reason) => setError(reason.message));
  }, []);
  useEffect(load, [load]);

  const blocked = members?.filter((member) => member.status === 'blocked').length;
  return (
    <>
      <header className="header">
        <strong>Library</strong>
        {members && <span>{blocked} blocked</span>}
      </header>
      <main>
        {error ? (
          <p className="error">
            Could not load the members: {error} <button onClick={load}>Try again</button>
          </p>
        ) : members ? (
          <Members
            members={members}
            onRemoved={(id) => setMembers((current) => current.filter((member) => member.id !== id))}
          />
        ) : (
          <p>Loading...</p>
        )}
      </main>
    </>
  );
}
