import { useEffect, useState } from 'react';
import { getMembers } from './api.js';
import Members from './members/Members.jsx';

export default function App() {
  const [blocked, setBlocked] = useState(0);
  useEffect(() => {
    getMembers().then((all) => setBlocked(all.filter((member) => member.status === 'blocked').length));
  }, []);
  return (
    <>
      <header className="header">
        <strong>Library</strong> <span>{blocked} blocked</span>
      </header>
      <main>
        <Members />
      </main>
    </>
  );
}
